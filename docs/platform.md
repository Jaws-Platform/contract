# Platform guide

A platform owner decides which operations and resources a repository may request and which settings belong to the platform. The examples grant a docs team a site publisher, a forecast team a training job and two service deployments, and a reports team a private bucket offering.

## Register accounts and load the platform

Start with the platform entry file in your protected platform repository. Each registry name loads a sibling file under `registries/`. In the example, `tooling`, `development`, `staging` and `production` name existing accounts. The registry uses fictional IDs. [Entry file](../examples/platform/platform.hcl) · [Account registry](../examples/platform/registries/accounts.hcl)

<!-- example: platform/platform.hcl -->
```hcl
contract_version = "0.8.0"
tooling_account  = "tooling"
registries       = ["accounts", "access", "pipelines", "profiles", "sites", "resource_types", "onboarding"]
```
<!-- end example -->

## Grant workforce access to AWS accounts

The candidate platform interface describes which people can sign in to AWS accounts through IAM Identity Center. Listing the optional `access` registry loads `registries/access.hcl`. Owners can instead place `account_access` blocks inline in the platform entry file. Resolving grants against AWS and applying assignments are planned owner-operated capabilities.

<!-- example: platform/registries/access.hcl -->
```hcl
# All names are fictional. Scopes include only registered member accounts.
account_access "company-audit" {
  group          = "Cloud Auditors"
  permission_set = "read_only"
  scope          = { organization = true }
}

account_access "research-operators" {
  group          = "Research Operators"
  permission_set = "administrator"
  scope          = { ou = ["Workloads", "Research"] }
}

account_access "production-review" {
  user           = "reviewer@example.org"
  permission_set = "read_only"
  scope          = { account = "production" }
}
```
<!-- end example -->

Each block selects exactly one existing Identity Center principal by its exact directory username (`user`) or group display name (`group`). A username may resemble an email address. Keep identity creation and group membership with the directory owner. During planning, resolve names to stable principal IDs in the configured identity store. An absent or ambiguous principal, or a name now bound to a different ID, requires owner review.

| Target in the example | Effective grant |
| --- | --- |
| `organization = true` | Cloud Auditors can select read-only access on every verified, enrolled, active member account in this AWS organization. |
| `ou = ["Workloads", "Research"]` | Research Operators can select administrator access on eligible accounts directly in Research or in any of its descendant OUs. The ordered path starts beneath the organization root. |
| `account = "production"` | The named reviewer can select read-only access on the one registered account with this alias. |

The first executor targets member accounts. It must exclude the management account from organization-wide and OU grants and reject a direct grant to it. Keep management-account assignments and break-glass recovery under their existing owner. Preview which accounts gain or lose access after a new enrollment or an OU move. Recheck the verified organization hierarchy before applying that plan.

The initial permission sets are `administrator` (AWS `AdministratorAccess`) and `read_only` (AWS `ReadOnlyAccess` plus explicit denies for `secretsmanager:GetSecretValue` and `kms:Decrypt`). A compute `profile` still selects workload capacity. An AWS CLI profile can refer to an assignment when a person signs in.

Grants add together. A person may select both permission sets if their grants permit them. A narrower grant cannot diminish a broader one. If multiple grants produce the same account, principal and permission-set assignment, record the contributing grants and reconcile the assignment once. Removing a declaration can remove its managed assignment only after its final supporting grant is gone. Preserve unrelated assignments, users, groups and credentials. Review existing permission-set policies, session durations and assignments before adopting them, especially where an existing owner also controls recovery access.

The future trusted executor must recheck principal identity, scope, policy revision and approval before applying a reviewed change. Show the reason for each addition or removal and verify that AWS completed the intended assignments. Existing role sessions can run until expiration after an assignment is removed. A project cannot declare workforce access. Project CI, Beacon and project workers have no authority to change these grants.

## Identify each project's repository

Use the repository's full HTTPS URL, including the Git host and every group or subgroup in its path. The examples enroll projects on GitHub.com, GitLab.com and a company Git host. The project team refers to its enrollment by the block label, such as `docs`. [Tested onboarding registry](../examples/platform/registries/onboarding.hcl)

<!-- example: platform/registries/onboarding.hcl -->
```hcl
onboarding "docs" {
  repository  = "https://github.com/example-org/product-docs"
  deployments = { publish = { pipeline = "public-site" } }
  site        = "product-docs"
}

onboarding "handbook" {
  repository  = "https://gitlab.com/example-org/staff-handbook"
  deployments = { publish = { pipeline = "staff-site" } }
  site        = "staff-handbook"
}

onboarding "forecast" {
  repository    = "https://git.example.com/engineering/ml/forecast-service"
  jobs          = { train = { pipeline = "model-training" } }
  deployments = {
    release        = { pipeline = "api-release", service = "forecast-api" }
    release-status = { pipeline = "status-release", service = "forecast-status" }
  }
  environments  = { dev = "development", prod = "production" }
  image_sources = ["forecast-images"]
}

onboarding "reports" {
  repository   = "https://git.example.org/teams/reports"
  environments = { dev = "development", stage = "staging", prod = "production" }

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

Use the same URL spelling in the enrollment and the submission, including path case, any port and any `.git` suffix. Omit credentials, query strings, fragments and a trailing slash. The URL identifies the source repository. Your build process handles checkout. At deployment time, the executor must verify the submitting identity through its configured trust mechanism and match it to the enrolled repository before resolving its named operation grant.

**Physical account isolation.** Resolve every enrollment environment through the account registry, including bindings with no current pipeline or resource grant. Every binding to a physical AWS account must have the same case-sensitive environment label. Projects may bind the same registered account at the same stage subject to their grants. Register each AWS account ID once. A second alias for the same ID cannot separate stages. Standalone bucket grants and site bindings retain their own approval and access requirements. [Cross-project rejection](../examples/rejected/stage-account-alias.hcl) · [Upgrade and recovery](../README.md#upgrade-from-060)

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

In the onboarding example above, `reports` omits both operation maps. Its `resource_grants["s3-bucket"]` grants creation through the listed offerings in the listed environments. Each list must be nonempty and distinct. Resolve every offering to this kind and every environment through this enrollment to a registered account. A site binding, named operation grant or permission to write objects grants no bucket creation rights.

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
3. Bind `deployments.publish.pipeline = "public-site"` and `site = "product-docs"` in the docs enrollment. The handbook enrollment binds its own `publish` operation to its private pipeline and site. [Onboarding registry](../examples/platform/registries/onboarding.hcl)

The docs team can now select its build directory. A file outside the ownership list stays protected. A project that tries to change the bound site is rejected. [Project guide](project.md#publish-the-docs-site)

## Bind named jobs and deployments

Use an exact operation label as the map key. Within one enrollment each label belongs to a single job or deployment. Other projects may reuse the same label. Each entry selects one pipeline of the matching workload kind. Omitting a map grants no operation of that kind. A container deployment also supplies `service`, the key for the owner's installed target. Site deployments continue to resolve the enrollment's `site`.

In the forecast example, `jobs.train` selects the training pipeline. The `release` deployment selects the protected API and its dev-to-prod route. The `release-status` deployment selects a separate status service and its production-only route. Review the resolved pipeline, service and stages whenever an owner edits a grant. Project inputs cannot redirect either deployment to its sibling's service or route. [Mixed enrollment](../examples/platform/registries/onboarding.hcl) · [Project inputs](../examples/projects/forecast.hcl)

Across all enrollments, a service key bound in an overlapping physical account must resolve to the same pipeline and ordered stage/account route. Two independent services in one account may have different routes. The declaration checks the keys and registered accounts. Verifying that two different keys do not alias the same installed physical target requires service installation and worker checks. Those checks and release execution are pending.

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

For the same repository, `api-release` specifies dev, the project's acceptance test, 15 minutes of observed health and approval before production. The `forecast` enrollment binds the two stage labels to different accounts and registers the image source. [Release stages](../examples/platform/registries/pipelines.hcl) · [Environment bindings](../examples/platform/registries/onboarding.hcl)

Set the complete service route in the ordered `stages` list. A dev experiment or production-only service has one target. Multi-stage routes run forward and end in prod. A three-account service uses dev, stage and prod, with each test, bake or approval attached to its target. The project may supply the delegated acceptance test. Admission and execution must separately verify the service target grant, bind the full route and its policy revision to one submitted digest and check prerequisites before changing each account. Schema conformance demonstrates the policy declaration. It grants no execution authority.

Look up each registry field, conditional pipeline requirement and gate form in the [platform field reference](reference/platform.md).
