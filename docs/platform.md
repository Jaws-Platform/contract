# Platform guide

Contract 0.22.0 writes a service pipeline as a [template with limits](#define-a-service-pipeline), and each project writes out the pipeline it runs. No released Core reads 0.22.0 yet, so stay on your current version until one does. To adopt it, update the platform and project headers together. Only `container-service` pipelines and their projects need other changes.

Keep the [owner entry](../templates/owner/.jaws/platform.hcl) at `.jaws/platform.hcl` in the protected owner repository. Load only named sibling registries under `.jaws/registries/`. [Layout and migration](../templates/README.md)

## Upgrade from 0.20.0

**Wait for a Core release that reads 0.22.0. None does yet.** No declaration version 0.21.0 exists. When Core is ready, update both declaration headers to 0.22.0 together. Only `container-service` pipelines and their deployments change. Other declarations need the header alone.

1. In the platform, replace `project_inputs` and `stages` on each service pipeline with a `build` block and one `stage` block per target. `verified_evaluation` has no replacement: no released component read it.
2. Declare each approver in `registries/identities.hcl`, with the public key that verifies their signature.
3. In each project, replace `inputs` with the pipeline's name, its `build` and its stages.

```hcl
# 0.20.0
pipeline "service-release" {
  workload       = "container-service"
  project_inputs = ["dockerfile"]
  stages = [
    { target = "dev", after_deploy = [{ test = "image.check" }] },
    { target = "prod", before_deploy = [{ approval = "platform-owner" }], after_deploy = [{ healthy_for = "5m" }] },
  ]
}

# 0.22.0, with the same values fixed for every project
pipeline "service-release" {
  workload = "container-service"

  build {
    dockerfile = { any = true }
    check      = "image"
  }

  stage "dev" {
    check = "image"
  }

  stage "prod" {
    approval    = "platform-owner"
    healthy_for = "5m"
  }
}
```

## Upgrade from 0.19.0

Update both declaration headers to 0.20.0 together. Nothing else changes. The release adds [GPU training and restore qualification](gpu.md).

## Upgrade from 0.18.0

Update both declaration headers to 0.19.0 together. Only `container-service` pipelines and their projects change. Other declarations need the header alone.

0.19.0 removes the `smoke_test` and `acceptance_test` inputs and the `project.acceptance_test` gate. The [check that the image names](image-check.md) replaces all three.

1. In the project, label the image with its check and remove both inputs. An `acceptance_test` had no released component that ran it, so move any owner tooling off that script first.
2. In the platform, remove both names from `project_inputs`. Put `test = "image.check"` in `after_deploy` of the first stage and remove every other `test` gate.

## Upgrade from 0.17.0

Update both declaration headers to 0.18.0 together. Nothing else changes. A `container-service` pipeline may delegate `dockerfile`, so a project can hand its image build to the platform's release workflow. From 0.22.0 a service pipeline does this with its [`build` block](#define-a-service-pipeline).

## Upgrade from 0.16.0

Update both declaration headers to 0.17.0 or later together. Nothing else changes. The release adds the [image repository offering and the `publish-image` workload](#offer-image-repositories-and-publishing).

## Upgrade from 0.15.0

Use the same header in both declarations, 0.17.0 for the current examples. Start with the [shared account](../examples/shared), [five-stage service](../examples/custom) or [resource grant and operator site](../examples/placements) example. Preserve the old readers, pinned declarations, reviews, state and recovery access together until work has drained. The examples below this section that use earlier versions document their original syntax.

1. Load `environments` and retire the `projects` registry. Declare each logical name once. Optional nonblank display names and descriptions affect the catalog only. The kind defaults to `workload`. Only workloads can host application operations. Associate every account with one environment reference, even when unused. The selected tooling alias must resolve to kind `tooling`. An owner that registers no account of kind `tooling` can select one of its workload accounts instead, from Core v0.28.0. That account then holds the provisioning state and executor as well as its workloads, and it remains a workload destination. Register the verified management account under kind `management`.
2. For regional placement set a region and supported workload names, then list active account references in promotion order. An empty active list permits onboarding. Each active name must be supported and unique. Sharing an account shares neither project permissions nor services. OU membership includes all active accounts.
3. Move each enrollment into exactly one application's nonempty `projects` map. Keep the global ID and repository URL. Replace targets and direct account maps with an explicit set of active environment references. Grants can narrow this set and approval scopes can narrow each grant. Keep repository requests literal. A service pipeline selects a nonempty forward subsequence of permitted names, with gates in authored order. No spelling implies a gate.
4. For owner-bound publications and mirrors use `placement = "operator"`, omit region, supported names and active accounts, and set each project’s `environments = []`. Managed hosting, services and resource grants require workload placement. Protected AWS destinations still exclude administrative accounts.
5. Review changes to resolved permissions, account IDs, regions and gates before switching. Reissue reviews for the new policy. Preserve recorded physical names, state keys and recovery bindings.

Write references as `environment.dev`, `environment["qa.eu"]` or `account.shared-development`. Quoting the whole reference, computing an index or reading extra attributes is invalid. In a dynamic account block use an explicit iterator such as `row` and pass the typed local table entry through `row.value.environment`.

<!-- example: shared/registries/applications.hcl -->
```hcl
application "catalog" {
  region                 = "us-east-1"
  supported_environments = [environment.dev, environment.prod]
  environments           = [account.shared-development, account.catalog-production]

  projects = {
    catalog-api = {
      repository    = "https://github.com/example/catalog-api"
      environments  = [environment.dev, environment.prod]
      image_sources = ["catalog-images"]
      deployments   = { release = { pipeline = "service-release", service = "catalog-api" } }
    }
  }
}

application "search" {
  region                 = "us-east-1"
  supported_environments = [environment.dev, environment.prod]
  environments           = [account.shared-development, account.search-production]

  projects = {
    search-api = {
      repository    = "https://github.com/example/search-api"
      environments  = [environment.dev]
      image_sources = ["search-images"]
      deployments   = { release = { pipeline = "development-only", service = "search-api" } }
    }
  }
}
```
<!-- end example -->

## Earlier contracts through 0.15.0


A platform owner decides which operations and resources a repository may request and which settings belong to the platform. The examples grant a docs team a site publisher, a forecast team a training job and two service deployments, and a reports team a private bucket offering.

## Register accounts and load the platform

Start with the platform entry file in your protected platform repository. Each registry name loads a sibling file under `registries/`. In the example, `tooling`, `development`, `staging` and `production` name existing accounts. The registry uses fictional IDs. [Entry file](../examples/platform/platform.hcl) · [Account registry](../examples/platform/registries/accounts.hcl)

Bind each workload account to the one environment it serves with `environment`, such as `environment = "prod"`. Every application or project `environments` entry that names the account must use that label, so a production account cannot be mapped as `dev`. Accounts with no environment, such as tooling or management, omit the field and cannot appear in an `environments` map. [Rejected bindings](../examples/rejected/account-environment.hcl)

<!-- example: platform/platform.hcl -->
```hcl
contract_version = "0.15.0"
tooling_account  = "tooling"
registries       = ["accounts", "organizations", "identities", "contacts", "pipelines", "profiles", "sites", "infrastructure", "projects"]
```
<!-- end example -->

## Share values with locals and expressions

From 0.15.0 the platform entry file and its registry files may compute values. Define shared values in `locals` blocks and reference them as `local.<name>`. All `locals` blocks in `platform.hcl` and the loaded registry files share one namespace, so a registry can use a value defined in the entry file or in another registry. Defining a name twice is an error. [Entry file](../examples/expressions/platform.hcl) · [Expected normalized declaration](../examples/expressions/expected.json)

<!-- example: expressions/platform.hcl -->
```hcl
contract_version = "0.15.0"
tooling_account  = local.tooling
registries       = ["accounts", "pipelines", "sites", "infrastructure", "projects"]

# Locals share one namespace across platform.hcl and every registry file.
locals {
  tooling = "tooling"
  org     = "example-org"
  domain  = "example.com"
}
```
<!-- end example -->

Attribute values may use the following. [Rejected files and their denials](../examples/expressions/rejected/errors.json)

| Syntax | Example |
| --- | --- |
| Local values | `local.stages`, `local.account_ids.development`, `local.site_files[0].path` |
| Interpolation and template directives | `"https://docs.${local.domain}/"`, `"%{if local.strict}strict%{endif}"`, heredocs |
| `for` expressions with an optional `if` | `[for a in local.audiences : a.name if a.internal]` |
| Conditionals and operators | `target == "prod" ? [...] : null`, `5 * 3`, `==`, `&&`, `!` |
| Splat and indexing | `local.site_files[*].path`, `local.account_ids["production"]` |
| `dynamic` blocks | One labeled block per element of a list, set, map or object |

A `dynamic` block generates labeled blocks from data. Its label names the block type to generate. `for_each` supplies the elements, `labels` gives the one label for each generated block and `content` is its body. Inside `labels` and `content`, an iterator named after the block type has a `key` and a `value`. Set `iterator = <name>` to rename it, which a nested `dynamic` block needs when it generates the same block type. Maps and objects generate in key order and lists in index order. A generated block is checked exactly like a written one, including duplicate labels. The account registry generates its workload accounts and their access grants. [Account registry](../examples/expressions/registries/accounts.hcl)

<!-- example: expressions/registries/accounts.hcl -->
```hcl
# Fictional account IDs for this example.
locals {
  account_ids = {
    tooling     = "111111111111"
    development = "222222222222"
    production  = "333333333333"
  }
  strict_production = true

  # One entry per workload account. The dynamic block below turns each into an account block.
  workload_accounts = {
    development = { environment = "dev", access = {} }
    production  = { environment = "prod", access = { read_only = ["reviewer@example.org"] } }
  }
}

account "tooling" {
  aws_account_id = local.account_ids[local.tooling]
  contacts       = "unmanaged"
}

# The iterator is named after the block type. It has a key and a value for each element.
dynamic "account" {
  for_each = local.workload_accounts
  labels   = [account.key]

  content {
    aws_account_id = local.account_ids[account.key]
    environment    = account.value.environment
    description    = account.key == "production" ? "Production workloads%{if local.strict_production} behind release approval%{endif}" : null

    # A nested dynamic block names its own iterator to keep the outer one readable.
    dynamic "access" {
      for_each = account.value.access
      iterator = grant
      labels   = [grant.key]

      content {
        users = grant.value
      }
    }
  }
}
```
<!-- end example -->

The site registry filters and projects its values from locals. [Site registry](../examples/expressions/registries/sites.hcl)

<!-- example: expressions/registries/sites.hcl -->
```hcl
locals {
  audiences = [
    { name = "staff", internal = true },
    { name = "contractors", internal = false },
  ]
  site_files = [
    { path = "index.html" },
    { path = "assets/site.css" },
  ]
}

site "product-docs" {
  url         = "https://docs.${local.domain}/"
  owned_files = local.site_files[*].path
}

site "staff-handbook" {
  url         = "https://handbook.${local.domain}/"
  audience    = [for a in local.audiences : a.name if a.internal]
  owned_files = [local.site_files[0].path]
}
```
<!-- end example -->

The pipeline registry builds its stages with a `for` expression and a conditional. [Pipeline registry](../examples/expressions/registries/pipelines.hcl)

<!-- example: expressions/registries/pipelines.hcl -->
```hcl
locals {
  site_inputs     = ["directory"]
  release_targets = ["dev", "prod"]
  soak_minutes    = 5 * 3
}

pipeline "public-site" {
  workload       = "site-publish"
  project_inputs = local.site_inputs
}

pipeline "staff-site" {
  workload       = "private-site"
  project_inputs = local.site_inputs
}

# A null value leaves the field out, so dev has no approval and prod has no soak.
pipeline "api-release" {
  workload       = "container-service"
  project_inputs = ["acceptance_test"]
  stages = [for target in local.release_targets : {
    target        = target
    before_deploy = target == "prod" ? [{ approval = "release-owner" }] : null
    after_deploy  = target == "dev" ? [{ test = "project.acceptance_test" }, { healthy_for = "${local.soak_minutes}m" }] : null
  }]
}
```
<!-- end example -->

This example uses Contract 0.15.0. From 0.22.0 a service pipeline is a [template](#define-a-service-pipeline), and the image names its [check](image-check.md).

The reader evaluates every expression first and then applies the schema and the cross-registry checks to the result, exactly as for literal values. These rules keep the result reviewable:

- A `null` attribute or object field is left out, so a conditional can omit an optional field. A `null` list element is rejected.
- Numbers must evaluate to whole numbers.
- Function calls are rejected. There are no variables, modules or references to other blocks, so the result depends only on the reviewed files.
- A local may reference other locals in any order. A cycle or an undefined name is rejected before any value is used.
- Written block labels, `contract_version` and `registries` stay literal. Only `labels` in a `dynamic` block computes a label. Project declarations stay literal.
- A refactor that evaluates to the same values is the same declaration. Compare the normalized output before and after to review one.

## Define a service pipeline

A service pipeline is a template. You write its stages, the steps in each, and either a value or a limit for everything a project writes. Each project then writes the same pipeline out with its own values, and the platform refuses one that does not fit. Two projects can use one template with different values. [Project side](project.md#write-out-a-service-pipeline)

<!-- example: shared/registries/pipelines.hcl -->
```hcl
pipeline "service-release" {
  workload = "container-service"

  build {
    dockerfile = { any = true }
    check      = "image"
  }

  stage "dev" {
    check = "image"
  }

  stage "prod" {
    approval    = "platform-owner"
    healthy_for = { min = "5m", max = "30m" }
  }
}

# This project builds its own image, so the template has no build block.
pipeline "development-only" {
  workload = "container-service"

  stage "dev" {
    check = "image"
  }
}
```
<!-- end example -->

| You write | A project must write |
| --- | --- |
| A value, such as `"image"` | That value. Durations compare by length, so `"300s"` matches `"5m"` |
| `{ min = "5m", max = "30m" }`, for `healthy_for` | A duration from 5 to 30 minutes, both ends included |
| `{ one_of = ["5m", "10m"] }` | One of those values |
| `{ any = true }`, for `dockerfile` | Any file inside its repository |

Every stage deploys. The other steps run around the deploy in one fixed order, whatever order you write them in: **approval, deploy, check, healthy_for**. The order of the stages is the order you write.

| Declaration | Meaning |
| --- | --- |
| `build` | The release workflow builds one linux/amd64 image from the Dockerfile's directory and runs the [check the image names](image-check.md) before publication. Omit the block when projects build their own images |
| `approval` | The named approver signs this release for this stage before anything changes there |
| `check` | The stage's host runs the image's check in the deployed container. Legal only in the first stage, which runs offline with no live secret. A later stage runs no project command |
| `healthy_for` | The new container keeps running, with no restart, for this long. It does not show that the service does its job |

Declare each approver once. The public key verifies their signatures, and the private key stays with the person.

<!-- example: shared/registries/identities.hcl -->
```hcl
# A fictional public key. The private half never enters this repository.
approver "platform-owner" {
  public_key = "ed25519:AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8="
}
```
<!-- end example -->

A range with `min` above `max` or a stage declared twice makes the template unusable. A reader reports that to you and not to each project. An approval must name a declared approver. The schema cannot check that, so the Core release that reads 0.22.0 will.

**A template does not enforce itself yet.** No released component reads its `build` block, checks that a project fits it, or reads its stages while a release runs. Until a Beacon release that runs pipelines is installed, a step holds only because you enrolled the host, the approval and the healthy period to match. Keep the two in step until then.

Projects cannot read your repository. Give each one a copy of its template, holding only the `pipeline` block, so that its CI can check a change early. [Published copy](../examples/shared/requests/catalog-api.pipeline.hcl)

## Group projects into applications

An application groups repositories that share regional placement and environment accounts. In this [worked example](../examples/applications/platform.hcl), the datasets and models repositories belong to the same research application. The owner registers the accounts once and references their aliases in the application.

<!-- example: applications/registries/applications.hcl -->
```hcl
application "research" {
  display_name = "Research Lab"
  description  = "Datasets and modeling tools."
  homepage     = "https://research.example.org"
  icon         = "assets/research.svg"
  tags         = { team = "science" }

  region       = "us-west-2"
  environments = { dev = "development", prod = "production" }
}

application "analytics" {
  region       = "us-west-2"
  environments = { prod = "production" }
}
```
<!-- end example -->

Each project selects its authorized subset of application environments through `targets`. An empty list selects none. Adding an environment to an application never expands a project's target list. The application supplies placement only. A project still needs its own operation or resource grant, identity, quota and any required approval. A standalone project can keep its own `environments` map. Combining a direct mapping with an application or declaring targets without an application is invalid.

<!-- example: applications/registries/projects.hcl -->
```hcl
project "datasets" {
  repository  = "https://git.example.org/science/datasets"
  application = "research"
  targets     = ["prod"]

  infrastructure_grants = {
    "s3-bucket" = {
      infrastructure       = ["private-bucket"]
      environments         = ["prod"]
      max_per_project      = 1
      allowed_names        = ["inputs"]
      approval_required_in = ["prod"]
    }
  }
}

project "models" {
  repository  = "https://git.example.org/science/models"
  application = "research"
  targets     = ["dev"]
}
```
<!-- end example -->

In the repository, `project = "datasets"` selects the owner’s `project "datasets"` block. The owner’s `infrastructure "private-bucket"` block defines one offering. The repository requests it with `uses` in a `resource` block. [Repository declaration](../examples/applications/project.hcl) · [Infrastructure registry](../examples/applications/registries/infrastructure.hcl)

Validate every application environment, including unused ones. Each alias must resolve to a registered account that declares the same `environment`. Across applications and standalone projects, each physical account can serve only one environment label. A regional executor must compare its protected target with the resolved account and region. A conflict requires review before any write. Changes to the application never relocate installed resources. Preserve their recorded bindings and review any migration separately.

### Place applications in an organization

The organization root and each nested OU can list applications as well as explicit accounts. Resolve all the named applications' environment accounts and combine them with the direct list. Here both applications use production, so the Science OU contains two distinct accounts in total.

<!-- example: applications/registries/organizations.hcl -->
```hcl
organization "company" {
  display_name = "Example Company"
  description  = "Shared engineering and research teams."
  accounts     = ["tooling"]

  ou "Workloads" {
    ou "Science" {
      applications = ["research", "analytics"]

      access "read_only" {
        groups = ["Science Auditors"]
      }
    }
  }
}
```
<!-- end example -->

A physical account can have one immediate parent. Reject conflicting declarations even through different aliases. For an organization split by stage, omit the application shortcut and list each account under its intended OU. An installation can also omit the organization tree entirely. Verify parentage in AWS and preview affected workforce access and contact inheritance before activation. Declaring placement never authorizes an account move.

### Describe catalog entries

The organization, OUs, accounts, applications, platform projects, infrastructure offerings, sites, compute profiles and pipelines accept optional `display_name`, `description`, `homepage`, `icon` and `tags`. The homepage is an HTTPS link. Treat icon references as inert text. Catalog tags map names to strings. These fields affect presentation only. Keep block labels as stable identifiers, preserve provider tags and never derive permissions from catalog metadata. A managed group's existing `display_name` still identifies the actual directory group.

## Grant workforce access to AWS accounts

Put an `access` block on the organization, OU or account whose access you are defining. Its label is the standard permission set. List groups by exact directory display name and people by exact directory username. A grant can contain either list or both. The optional `organizations` registry describes placement. An account can have a direct grant without a declared organization tree. The candidate contract describes owner intent. AWS preview and apply are planned Core capabilities.

<!-- example: platform/registries/organizations.hcl -->
```hcl
organization "company" {
  primary_contact = "head-office"
  contacts = {
    billing    = "finance"
    security   = "security-desk"
    operations = "platform-ops"
  }

  access "read_only" {
    groups = ["Cloud Auditors"]
  }

  ou "Workloads" {
    primary_contact = "field-office"
    contacts        = { operations = "platform-ops" }

    ou "Research" {
      accounts = ["development", "staging"]
      contacts = { operations = "research-ops" }

      access "administrator" {
        groups = ["Research Operators"]
      }
    }
  }
}
```
<!-- end example -->

Organization grants cover every verified, active, registered member account, including those outside the OUs shown. OU grants reach eligible accounts at or below that OU. Each `accounts` list records expected immediate placement. Core must verify actual membership and parentage in AWS before using it. A newly enrolled account or a move calls for a new owner preview. The first executor excludes the management account and rejects a direct grant to it.

<!-- example: platform/registries/accounts.hcl -->
```hcl
# Fictional account IDs for this example.
account "tooling" {
  aws_account_id = "111111111111"
  contacts       = "unmanaged"
}

account "development" {
  aws_account_id = "222222222222"
  environment    = "dev"
}

account "staging" {
  aws_account_id = "444444444444"
  environment    = "stage"
  contacts       = "inherit"
}

account "production" {
  aws_account_id     = "333333333333"
  environment        = "prod"
  primary_contact    = "field-office"
  unmanaged_contacts = ["operations"]

  contacts = {
    billing = {
      name  = "Production Finance"
      title = "Billing Operations"
      email = "production-finance@example.org"
      phone = "+1 202 555 0105"
    }
  }

  access "read_only" {
    users = ["reviewer@example.org"]
  }
}

account "management" {
  aws_account_id = "555555555555"
  contacts       = "inherit"
}
```
<!-- end example -->

The two permission sets are `administrator` (AWS `AdministratorAccess`) and `read_only` (AWS `ReadOnlyAccess` with explicit denies for `secretsmanager:GetSecretValue` and `kms:Decrypt`). Direct and inherited grants add together. In this example, Research Operators can select administrator in development and staging. Cloud Auditors can select read-only on every eligible account. The individual production reviewer receives read-only there. A person with both permission sets chooses one at sign-in. [AWS account assignments](https://docs.aws.amazon.com/singlesignon/latest/userguide/assignusers.html)

### Who maintains group membership

A group named in an access block can stay with its current directory owner. For a team that wants to review its roster in Git, the optional `identities` registry declares a native IAM Identity Center group and its desired direct members. The local block label identifies the declaration. Access blocks use the group's `display_name`. Each member must already exist in the connected directory.

<!-- example: platform/registries/identities.hcl -->
```hcl
# Fictional existing user in a group managed through the native Identity Center directory.
managed_group "research" {
  display_name = "Research Operators"
  members      = ["analyst@example.org"]
}
```
<!-- end example -->

JAWS must preview creation or explicit adoption before managing the complete roster of a native group. An existing group with the same display name requires a verified ownership handoff. An explicit `members = []` proposes clearing that group's roster. Retiring the declaration preserves the group and its members for handoff. Referencing an externally managed group in a grant leaves its roster with its directory owner. The identity provider continues to handle sign-in, MFA and user lifecycle. [AWS group membership](https://docs.aws.amazon.com/singlesignon/latest/userguide/adduserstogroups.html) · [Synchronizing external directories](https://docs.aws.amazon.com/singlesignon/latest/userguide/provision-automatically.html)

### What the owner preview must explain

Adding another analyst to Research Operators changes one group membership. The existing group assignments give that person administrator in development and staging. The preview should name those accounts, the permission set and the source OU even when the assignment diff is empty. Show direct and inherited access separately by source, and keep every source when several grants produce one physical assignment. Removing a direct grant can leave a group grant in effect.

Resolve names to stable IDs and compare declared membership, verified placement and actual assignments with the last reviewed customer-owned state. A group can also grant access to other accounts or applications. Identify those effects before changing a roster and hold a change whose impact the owner cannot verify. Recheck the evidence before apply. Preserve external assignments, management-account access, independent recovery and V1 permission-set durations during adoption. Existing AWS sessions can remain valid until expiry. Only an owner-authorized workflow may change rosters or assignments. [AWS session lifetime](https://docs.aws.amazon.com/singlesignon/latest/userguide/authconcept.html)

## Manage AWS account contacts

Add `"contacts"` to `registries` to load the protected platform’s `.jaws/registries/contacts.hcl`. Keep named `primary_contact` and `alternate_contact` blocks together in that file. The primary record contains the full name, phone and mailing address. Each alternate record contains the name, title, email and phone. A primary contact is separate from the root sign-in email. Use the matching record kind whenever you refer to a label. A missing or wrong-kind label blocks the configuration. [Contact registry](../examples/platform/registries/contacts.hcl) · [Primary fields](https://docs.aws.amazon.com/accounts/latest/APIReference/API_ContactInformation.html) · [Alternate fields](https://docs.aws.amazon.com/accounts/latest/APIReference/API_PutAlternateContact.html)

An organization or OU selects named defaults with `primary_contact = "head-office"` and `contacts = { billing = "finance" }`. A registered member inherits each role independently from the nearest declaring OU in its verified ancestry, then the organization. The member can omit `contacts` or set `contacts = "inherit"`. Its `contacts` map can override any alternate role while retaining inheritance for the remaining roles. Its separate `primary_contact` field overrides primary. Each override selects a complete named record or supplies a complete inline record. Removing an override reveals the applicable default. Empty selections with no applicable record leave that role unmanaged. [Organization and nested OU defaults](../examples/platform/registries/organizations.hcl)

<!-- example: platform/registries/accounts.hcl -->
```hcl
# Fictional account IDs for this example.
account "tooling" {
  aws_account_id = "111111111111"
  contacts       = "unmanaged"
}

account "development" {
  aws_account_id = "222222222222"
  environment    = "dev"
}

account "staging" {
  aws_account_id = "444444444444"
  environment    = "stage"
  contacts       = "inherit"
}

account "production" {
  aws_account_id     = "333333333333"
  environment        = "prod"
  primary_contact    = "field-office"
  unmanaged_contacts = ["operations"]

  contacts = {
    billing = {
      name  = "Production Finance"
      title = "Billing Operations"
      email = "production-finance@example.org"
      phone = "+1 202 555 0105"
    }
  }

  access "read_only" {
    users = ["reviewer@example.org"]
  }
}

account "management" {
  aws_account_id = "555555555555"
  contacts       = "inherit"
}
```
<!-- end example -->

| Account and verified placement | Primary | Billing | Security | Operations |
| --- | --- | --- | --- | --- |
| Development at `Workloads/Research`, implicit inheritance | `field-office` from Workloads | `finance` from organization | `security-desk` from organization | `research-ops` from Research |
| Staging at `Workloads/Research`, explicit inheritance | `field-office` from Workloads | `finance` from organization | `security-desk` from organization | `research-ops` from Research |
| Production at the organization root | `field-office` selected on the account | Inline record on the account | `security-desk` from organization | Preserve live value |
| Tooling with `contacts = "unmanaged"` | Preserve live value | Preserve live value | Preserve live value | Preserve live value |
| Verified management account with `contacts = "inherit"` | `head-office` from organization | `finance` from organization | `security-desk` from organization | `platform-ops` from organization |

The executor identifies the management account from AWS. It receives organization defaults only with `contacts = "inherit"`. Explicit account overrides can select individual management-account records. OUs supply defaults to verified members. An account without verified organization membership receives no inherited contacts. The executor must hold an affected account when organization or placement verification fails or a declared placement disagrees with AWS. A move confirmed in AWS may change defaults.

Use `contacts = "unmanaged"` to preserve all four AWS contacts. Use `unmanaged_contacts` with any distinct roles from `primary`, `billing`, `security` and `operations` to preserve just those records. Reject an override of a role listed in `unmanaged_contacts`. Reject `contacts = "unmanaged"` when paired with `primary_contact` or any `unmanaged_contacts` list. If a previously owned role becomes unmanaged through an opt-out or the loss of its last applicable declaration, release ownership and preserve its live AWS value. Deleting an alternate contact requires a separate operation.

A selected primary record replaces the whole record. An omitted optional field that has a live value is a proposed clear. The executor must qualify clear behavior with AWS readback before enabling clears. The protected preview must show the verified account ID, the source and exact field changes for each role, and distinct adoption and release actions. Review all affected accounts when a default or verified placement changes. Only an owner-authorized apply through a supporting executor can change live contacts. Complete any applicable V1 single-writer ownership handoff and preserve independent recovery access. Store real values and detailed previews in the protected owner workspace. [Contact conformance](../tests/contract/test_contacts.py) · [Project-side denial](../examples/rejected/account-contacts.hcl)

## Identify each project's repository

Use the repository's full HTTPS URL, including the Git host and every group or subgroup in its path. The examples enroll projects on GitHub.com, GitLab.com and a company Git host. The project team refers to its enrollment by the block label, such as `docs`. [Tested projects registry](../examples/platform/registries/projects.hcl)

<!-- example: platform/registries/projects.hcl -->
```hcl
project "docs" {
  repository  = "https://github.com/example-org/product-docs"
  deployments = { publish = { pipeline = "public-site" } }
  site        = "product-docs"
}

project "handbook" {
  repository  = "https://gitlab.com/example-org/staff-handbook"
  deployments = { publish = { pipeline = "staff-site" } }
  site        = "staff-handbook"
}

project "forecast" {
  repository    = "https://git.example.com/engineering/ml/forecast-service"
  jobs          = { train = { pipeline = "model-training" } }
  deployments = {
    release        = { pipeline = "api-release", service = "forecast-api" }
    release-status = { pipeline = "status-release", service = "forecast-status" }
  }
  environments  = { dev = "development", prod = "production" }
  image_sources = ["forecast-images"]
}

project "reports" {
  repository   = "https://git.example.org/teams/reports"
  environments = { dev = "development", stage = "staging", prod = "production" }

  infrastructure_grants = {
    "s3-bucket" = {
      infrastructure       = ["private-bucket"]
      environments         = ["dev", "prod"]
      max_per_project      = 2
      allowed_names        = ["results", "archive"]
      approval_required_in = ["prod"]
    }
  }
}

project "cost-reports" {
  repository   = "https://git.example.org/teams/cost-reports"
  name_prefix  = "finance"
  environments = { dev = "development", prod = "production" }

  infrastructure_grants = {
    "s3-bucket" = {
      infrastructure       = ["private-bucket"]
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

**Physical account isolation.** Resolve every enrollment environment through the account registry, including bindings with no current pipeline or resource grant. Each bound account must declare the binding label as its `environment`. Every binding to a physical AWS account must have the same case-sensitive environment label. Projects may bind the same registered account at the same stage subject to their grants. Register each AWS account ID once. A second alias for the same ID cannot separate stages. Standalone bucket grants and site bindings retain their own approval and access requirements. [Cross-project rejection](../examples/rejected/stage-account-alias.hcl) · [Upgrade and recovery](../README.md#upgrade-from-060)

## Choose a project-wide resource name prefix

The `reports` enrollment above omits `name_prefix`. The `cost-reports` enrollment sets it to `"finance"` once for every environment. Use lowercase ASCII letters, digits and internal hyphens. The executor validates the complete physical name against each resource kind's naming rules. A later prefix change or removal applies only to future allocations.

Both teams declare `resource "results"`. The following examples assume a new allocation in the registered production account `333333333333`. [Reports project](../examples/projects/reports.hcl) · [Cost reports project](../examples/projects/cost-reports.hcl) · [Accounts](../examples/platform/registries/accounts.hcl)

| Project | S3 availability | Physical name in preview |
| --- | --- | --- |
| Prefix omitted | `results` available | `results` |
| `name_prefix = "finance"` | `finance-results` available | `finance-results` |
| `name_prefix = "finance"` | Confirmed collision on `finance-results`, fallback available | `finance-results-333333333333` |

Only a confirmed collision allows the fallback. Take the 12-digit ID from the verified target workload account. Hold an inconclusive check. If the fallback is taken, invalid, or longer than 63 characters, request another permitted logical name. Apply uses the reviewed name. If that name becomes unavailable, require a fresh preview and any applicable approval. After an uncertain create, reconcile the original reservation and binding before retrying.

The prefix also applies to new project roles and workers when the platform creates them. Shared tooling uses its own unbranded platform-scoped names. Owner-supplied role ARNs, AWS-assigned identifiers, application object-key paths and CLI names keep their existing meanings.

## Grant a private bucket

Define the offering under a label your projects can select. The built-in `s3-bucket` kind requires private visibility and retention on removal. Omit `versioning` to enable it by default, or explicitly set it to `true`. The schema rejects `false`. The platform controls encryption, physical naming and access. [Infrastructure](../examples/platform/registries/infrastructure.hcl)

<!-- example: platform/registries/infrastructure.hcl -->
```hcl
infrastructure "private-bucket" {
  kind       = "s3-bucket"
  visibility = "private"
  on_removal = "retain"
}
```
<!-- end example -->

In the projects example above, `reports` omits both operation maps. Its `infrastructure_grants["s3-bucket"]` grants creation through the listed offerings in the listed environments. Each list must be nonempty and distinct. Resolve every offering to this kind and every environment through this enrollment to a registered account. A site binding, named operation grant or permission to write objects grants no bucket creation rights.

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

1. Define the site URL. Add ownership limits if needed. Here, `product-docs` owns the exact keys `index.html` and `assets/site.css`. The staff handbook has its own site and audience. [Site registry](../examples/platform/registries/sites.hcl)
2. Offer the `public-site` pipeline with the built-in `site-publish` workload. Its only delegated input is `directory`. [Pipeline registry](../examples/platform/registries/pipelines.hcl)
3. Bind `deployments.publish.pipeline = "public-site"` and `site = "product-docs"` in the docs enrollment. The handbook enrollment binds its own `publish` operation to its private pipeline and site. [Projects registry](../examples/platform/registries/projects.hcl)

The docs team can now select its build directory. A file outside the ownership rules stays protected. A project that tries to change the bound site is rejected. [Project guide](project.md#publish-the-docs-site)

### Whole directories and generated asset names

Omit both ownership fields for a site with a dedicated destination directory or origin prefix. The publisher treats that as `owned_paths = ["**"]` within the bound destination. The build supplies the files. Set `owned_paths` to narrow the publisher's scope. The list accepts both literal paths and wildcards, as in `["index.html", "assets/**"]`. Paths are canonical and relative to the bound destination. A single `*` matches within one segment, so `assets/*.css` matches `assets/main.css`. A whole `**` segment matches across directories, so `assets/**` also matches `assets/css/main.css`. Legacy `owned_files` entries keep their existing behavior, including when they overlap with `owned_paths`. An explicit `owned_files = []` on its own grants no keys.

<!-- example: site-ownership/sites.hcl -->
```hcl
site "docs-with-own-origin" {
  url = "https://docs.example.com/"
}
```
<!-- end example -->

With the default or an explicit `owned_paths` rule, the publisher can create a matching key from the build. Updating or removing an existing key requires its recorded digest from a verified publication. A destination-only key with no ownership record stays in place. A new build that collides with an unrecorded object, or a recorded object whose bytes have changed, must report a conflict. A publisher must reject an empty artifact in either case. Core keeps the record in protected storage and updates it after a verified publish. Seed an existing site from its verified release once. [Site ownership example](../examples/site-ownership/sites.hcl)

## Bind named jobs and deployments

Use an exact operation label as the map key. Within one enrollment each label belongs to a single job or deployment. Other projects may reuse the same label. Each entry selects one pipeline of the matching workload kind. Omitting a map grants no operation of that kind. A container deployment also supplies `service`, the key for the owner's installed target. Site deployments continue to resolve the enrollment's `site`.

In the forecast example, `jobs.train` selects the training pipeline. The `release` deployment selects the protected API and its dev-to-prod route. The `release-status` deployment selects a separate status service and its production-only route. Review the resolved pipeline, service and stages whenever an owner edits a grant. Project inputs cannot redirect either deployment to its sibling's service or route. [Mixed enrollment](../examples/platform/registries/projects.hcl) · [Project inputs](../examples/projects/forecast.hcl)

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

That example uses Contract 0.15.0. From 0.22.0, write a service as a [template](#define-a-service-pipeline). For the same repository, `api-release` specifies dev, the project's acceptance test, 15 minutes of observed health and approval before production. The `forecast` enrollment binds the two stage labels to different accounts and registers the image source. [Release stages](../examples/platform/registries/pipelines.hcl) · [Environment bindings](../examples/platform/registries/projects.hcl)

Set the complete service route in the pipeline's stages, in order. A dev experiment or production-only service has one target. Multi-stage routes run forward and end in prod. A three-account service uses dev, stage and prod, with each step in its own stage. Admission and execution must separately verify the service target grant, bind the full route and its policy revision to one submitted digest and check prerequisites before changing each account. Schema conformance demonstrates the policy declaration. It grants no execution authority.

Look up each registry field, conditional pipeline requirement and template form in the [platform field reference](reference/platform.md).


## Grant managed public hosting

Bind one enrolled project to a public site with an HTTPS root URL and a `hosting` object.
Select the project's logical resource label, environment and approved public Route 53 zone.
Optionally select a relative HTML error page. The runtime secures the custom hostname with a
certificate in ACM in `us-east-1`.

Register a private S3 offering and name it in the default `origin = { uses = "site-bucket" }`
of the static-site offering. In the S3 kind grant, authorize the offering under
`dependencies = { "public-static-site" = ["site-bucket"] }`. Add it to the S3
`infrastructure` list only when the project may request a bucket directly.
A composed hosting request checks the dependency grant and the bucket declaration's
direct grant. Both grants must cover the same enrolled environment. The dedicated origin shares the existing S3 ceiling with other bucket offerings.
Hosting has its own ceiling. Approval required by either grant governs the pair.
Removing the request retains the site, origin, object versions and both slots.

Keep previously published sites on their existing bindings until an owner reviews and adopts the
exact live site. Private sites continue to use their separate audience and mount settings.
[Default origin](../examples/managed-static-site/platform.hcl) · [Caller-selected origin](../examples/managed-static-site/composed-platform.hcl)

## Offer image repositories and publishing

Register an `image-repository` offering for each visibility you allow. A `public` repository serves anonymous pulls. A `private` one stays inside its account. The choice is permanent for a created repository, and removing a request retains the repository and its slot. [Offerings and pipeline](../examples/images/platform.hcl)

<!-- example: images/platform.hcl -->
```hcl
contract_version = "0.22.0"
tooling_account  = "tools"
registries       = ["environments", "accounts", "applications"]

infrastructure "public-image" {
  kind       = "image-repository"
  visibility = "public"
  on_removal = "retain"
}

infrastructure "private-image" {
  kind       = "image-repository"
  visibility = "private"
  on_removal = "retain"
}

pipeline "image-release" {
  workload           = "publish-image"
  project_inputs     = ["repository"]
  github_environment = "publish"
}
```
<!-- end example -->

Grant the kind under `infrastructure_grants["image-repository"]`, with the same ceiling, environment, name and approval fields as a bucket grant. The grant must list `infrastructure` and takes no `dependencies`. A project can then request its repository before it has built an image.

Bind a job to a `publish-image` pipeline to let the project's repository push. The pipeline delegates exactly one input, `repository`, and fixes `github_environment`. Only runs of the enrolled repository in that protected GitHub environment may push, and only to repositories the project itself declares. [Enrollment](../examples/images/registries/applications.hcl)

<!-- example: images/registries/applications.hcl -->
```hcl
application "gateway" {
  region                 = "us-east-1"
  supported_environments = [environment.prod]
  environments           = [account.production]

  projects = {
    gateway = {
      repository   = "https://github.com/example/gateway"
      environments = [environment.prod]
      jobs         = { publish = { pipeline = "image-release" } }
      infrastructure_grants = {
        "image-repository" = {
          infrastructure  = ["public-image", "private-image"]
          environments    = [environment.prod]
          max_per_project = 2
          allowed_names   = ["gateway", "gateway-builds"]
        }
      }
    }
  }
}
```
<!-- end example -->

The executor must check that every `repository` input names an image repository declared by the same project, in an environment the grant covers. It derives the publisher's trust from the enrollment's exact repository URL and the pipeline's environment name. Project inputs cannot widen either. Schema conformance grants no push authority.
