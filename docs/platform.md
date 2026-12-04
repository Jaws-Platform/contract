# Platform guide

A platform owner decides which operations and resources a repository may request and which settings belong to the platform. The examples grant a docs team a site publisher, a forecast team training and release pipelines, and a reports team a private bucket offering.

## Register accounts and load the platform

Start with the platform entry file in your protected platform repository. Each registry name loads a sibling file under `registries/`. In the example, `tooling`, `development` and `production` name existing accounts. The registry uses fictional IDs. [Entry file](../examples/platform/platform.hcl) · [Account registry](../examples/platform/registries/accounts.hcl)

<!-- example: platform/platform.hcl -->
```hcl
contract_version = "0.6.0"
tooling_account  = "tooling"
registries       = ["accounts", "pipelines", "profiles", "sites", "resource_types", "onboarding"]
```
<!-- end example -->

## Identify each project's repository

Use the repository's full HTTPS URL, including the Git host and every group or subgroup in its path. The examples enroll projects on GitHub.com, GitLab.com and a company Git host. The project team refers to its enrollment by the block label, such as `docs`. [Tested onboarding registry](../examples/platform/registries/onboarding.hcl)

<!-- example: platform/registries/onboarding.hcl -->
```hcl
onboarding "docs" {
  repository = "https://github.com/example-org/product-docs"
  pipelines  = ["public-site"]
  site       = "product-docs"
}

onboarding "handbook" {
  repository = "https://gitlab.com/example-org/staff-handbook"
  pipelines  = ["staff-site"]
  site       = "staff-handbook"
}

onboarding "forecast" {
  repository    = "https://git.example.com/engineering/ml/forecast-service"
  pipelines     = ["model-training", "api-release"]
  environments  = { dev = "development", prod = "production" }
  image_sources = ["forecast-images"]
}

onboarding "reports" {
  repository   = "https://git.example.org/teams/reports"
  pipelines    = []
  environments = { dev = "development", stage = "development", prod = "production" }

  resource_grants = {
    "s3-bucket" = {
      resource_types       = ["private-bucket"]
      environments         = ["dev", "prod"]
      max_per_project      = 2
      allowed_names        = ["results", "archive"]
      approval_required_in = ["prod"]
    }
  }
}

onboarding "cost-reports" {
  repository   = "https://git.example.org/teams/cost-reports"
  name_prefix  = "finance"
  pipelines    = []
  environments = { dev = "development", prod = "production" }

  resource_grants = {
    "s3-bucket" = {
      resource_types       = ["private-bucket"]
      environments         = ["dev", "prod"]
      max_per_project      = 2
      allowed_names        = ["results"]
      approval_required_in = ["prod"]
    }
  }
}
```
<!-- end example -->

Use the same URL spelling in the enrollment and the submission, including path case, any port and any `.git` suffix. Omit credentials, query strings, fragments and a trailing slash. The URL identifies the source repository. Your build process handles checkout. At deployment time, the executor must verify the submitting identity through its configured trust mechanism and match it to the enrolled repository before applying the pipeline grants.

**Upgrading an existing enrollment.** Set `contract_version = "0.6.0"` in the platform and project files when the executor supports this version. Existing enrollments can omit `name_prefix`. Existing and in-flight resources keep their recorded names, state and lock locations, and recovery access. [Upgrade from 0.5.0](../README.md#upgrade-from-050)

## Choose a project-wide resource name prefix

The `reports` enrollment above omits `name_prefix`. The `cost-reports` enrollment sets it to `"finance"` once for every environment. Use lowercase ASCII letters, digits and internal hyphens. The executor validates the complete physical name against each resource kind's naming rules. A later prefix change or removal applies only to future allocations.

Both teams declare `resource "results"`. The following examples assume a new allocation in the registered production account `333333333333`. [Reports project](../examples/projects/reports.hcl) · [Cost reports project](../examples/projects/cost-reports.hcl) · [Accounts](../examples/platform/registries/accounts.hcl)

| Onboarding | S3 availability | Physical name in preview |
| --- | --- | --- |
| Prefix omitted | `results` available | `results` |
| `name_prefix = "finance"` | `finance-results` available | `finance-results` |
| `name_prefix = "finance"` | Confirmed collision on `finance-results`, fallback available | `finance-results-333333333333` |

Only a confirmed collision allows the fallback. Take the 12-digit ID from the verified target workload account. Hold an inconclusive check. If the fallback is taken, invalid, or longer than 63 characters, request another permitted logical name. Apply uses the reviewed name. If that name becomes unavailable, require a fresh preview and any applicable approval. After an uncertain create, reconcile the original reservation and binding before retrying.

The prefix also applies to new project roles and workers when the platform creates them. Shared tooling uses its own unbranded platform-scoped names. Owner-supplied role ARNs, AWS-assigned identifiers, application object-key paths and CLI names keep their existing meanings.

## Grant a private bucket

Define the offering under a label your projects can select. The built-in `s3-bucket` kind requires private visibility and retention on removal. Omit `versioning` to enable it by default, or explicitly set it to `true`. The schema rejects `false`. The platform controls encryption, physical naming and access. [Resource types](../examples/platform/registries/resource_types.hcl)

<!-- example: platform/registries/resource_types.hcl -->
```hcl
resource_type "private-bucket" {
  kind       = "s3-bucket"
  visibility = "private"
  on_removal = "retain"
}
```
<!-- end example -->

In the onboarding example above, `reports` has `pipelines = []`. Its `resource_grants["s3-bucket"]` grants creation through the listed offerings in the listed environments. Each list must be nonempty and distinct. Resolve every offering to this kind and every environment through this enrollment to a registered account. A site binding, pipeline grant or permission to write objects grants no bucket creation rights.

| Grant field | Effect for the reports team |
| --- | --- |
| `max_per_project = 2` | All granted environments and offering labels for the kind share two slots. Zero pauses creation. Each managed bucket counts once from reservation through retention. Re-enrolling the project preserves its usage. Other projects and unmanaged buckets are outside its quota. |
| `allowed_names = ["results", "archive"]` | Only these exact, case-sensitive logical labels qualify. A listed name reserves no slot. Omit this field to let the project choose any contract-valid label. |
| `approval_required_in = ["prod"]` | A prod change requires separate platform approval. The grant supplies standing approval in dev. Every listed environment must appear in the grant. Omit this field when the grant suffices for every granted environment, including prod. |

### What the trusted provisioner must check

1. **Validate and preview.** Authenticate the requester against the project's enrolled repository. Load protected platform policy, validate both declarations, and resolve the offering, kind, logical name, environment and target account. Reject unsupported versions, fields, restrictions or settings before any write. Show the effective settings, physical destination if known, intended access, policy revision and current quota usage. A denial identifies the grant and failing field. A preview reserves no capacity.
2. **Recheck at apply.** Verify the caller, enrollment, target, current grant, name, settings and quota against the reviewed plan. In an approval-required environment, verify approval from the owner or designated approver through the protected platform path. It must cover this project, environment, account, settings, intended access, plan identity and governing policy revision. Hold an unapproved change before reservation or AWS changes. A changed plan or policy requires a fresh preview and any required approval. A project identity may submit an apply. Only a platform role may approve it.
3. **Reserve before creating.** Atomically claim a slot for the project and built-in kind and record the stable request, binding, target account and intended physical name in the protected provisioning table. Count in-flight, ready and retained resources. With one slot left, two previews through different offerings or environments can qualify, but only the first reservation may create. Approval consumes no capacity. A retry uses the same binding and slot.
4. **Provision and verify readiness.** Only the trusted provisioner assumes the scoped provisioning role and runs the platform-pinned OpenTofu, provider and module. Verify the target, private access, encryption, versioning, retained version history and scoped data access before returning the binding with the logical name, physical location, allowed prefix and separate data identity. If creation or access setup is incomplete, keep the slot. Before resuming an uncertain create, establish ownership from trustworthy evidence. A matching bucket name alone leaves the request pending reconciliation.
5. **Retain and recover.** Removing or renaming a declaration preserves the bucket, its object versions, recovery access and its slot. A tighter grant must flag existing violations, allow inspection and owner-authorized remediation, and deny new violations. Ordinary access still follows its data grants. Release capacity only after verified absence or an explicit owner-authorized transfer. Keep customer bindings, approvals and recovery receipts in the private customer workspace. The customer owns the encrypted, versioned and locked OpenTofu state backend, the provisioning table with point-in-time recovery, and independent recovery access.

The project guide follows an allowed request and shows why four declarations are rejected. [Project bucket example](project.md#request-a-private-bucket)

## Give a repository its site

1. Define the site URL and list the exact files the publisher owns. Here, `product-docs` owns `index.html` and `assets/site.css`. The staff handbook has its own site and audience. [Site registry](../examples/platform/registries/sites.hcl)
2. Offer the `public-site` pipeline with the built-in `site-publish` workload. Its only delegated input is `directory`. [Pipeline registry](../examples/platform/registries/pipelines.hcl)
3. Grant the docs repository that pipeline in `onboarding "docs"` and bind it to `site = "product-docs"`. A second enrollment grants the handbook repository its private pipeline. [Onboarding registry](../examples/platform/registries/onboarding.hcl)

The docs team can now select its build directory. A file outside the ownership list stays protected. A project that tries to change the bound site is rejected. [Project guide](project.md#publish-the-docs-site)

## Offer training and service releases

The platform defines a compute profile once. [Compute profiles](../examples/platform/registries/profiles.hcl)

<!-- example: platform/registries/profiles.hcl -->
```hcl
profile "gpu-small" {
  instance_type = "g6.xlarge"
  market        = "on-demand"
  max_hours     = 4
}
```
<!-- end example -->

The `model-training` pipeline includes `gpu-small` in `allowed_profiles` and exposes `profile` in `project_inputs`. It also fixes the readable dataset and writable model location. The project chooses from those grants. [Training pipeline](../examples/platform/registries/pipelines.hcl)

For the same repository, `api-release` deploys to dev, runs the project's acceptance test, observes health for 15 minutes and requires approval before deploying to prod. The `forecast` onboarding maps the stage names to accounts and registers the image source. The project can submit a release independently of its training runs. [Release stages](../examples/platform/registries/pipelines.hcl) · [Environment bindings](../examples/platform/registries/onboarding.hcl)

Look up each registry field, conditional pipeline requirement and gate form in the [platform field reference](reference/platform.md).
