[![JAWS](https://raw.githubusercontent.com/Jaws-Platform/jaws-branding/main/assets/banner/jaws-readme-banner.png)](https://github.com/Jaws-Platform)

# contract

[![GitHub release](https://img.shields.io/github/v/release/Jaws-Platform/contract?label=release)](https://github.com/Jaws-Platform/contract/releases/latest)
[![CI](https://github.com/Jaws-Platform/contract/actions/workflows/ci.yml/badge.svg?event=pull_request)](https://github.com/Jaws-Platform/contract/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Jaws-Platform/contract/blob/main/LICENSE)

The JAWS contract defines two HCL interfaces that share one version. A platform owner grants named operations and resource offerings to enrolled repositories. A project team uses its grants to submit deployments and jobs or request private storage and managed public hosting. The platform owner can declare workforce access, native directory group rosters and desired AWS account contacts. Account contact preview and apply require a supporting owner-operated executor.


Contract 0.22.0 writes a service pipeline as a [template with limits](docs/platform.md#define-a-service-pipeline), and each project [writes out the pipeline it runs](docs/project.md#write-out-a-service-pipeline). No released Core reads 0.22.0 yet, so stay on your current version until one does. To adopt it, update the platform and project headers together. Only service pipelines and their projects need [other changes](docs/platform.md#upgrade-from-0200).

From 0.16.0, keep the assigned project ID and literal values. Update the header with your platform owner. 0.17.0 adds [image repositories and the `publish-image` workload](docs/platform.md#offer-image-repositories-and-publishing). 0.18.0 lets a service pipeline delegate the image build. 0.19.0 replaces project smoke and acceptance scripts with one [check that the image names](docs/image-check.md). 0.20.0 adds [GPU training and restore qualification](docs/gpu.md). See the [application migration guide](docs/platform.md#upgrade-from-0150) for current examples. Older examples retain their original version.

## Repository layout

Keep [.jaws/platform.hcl](templates/owner/.jaws/platform.hcl) and [.jaws/registries/](templates/owner/.jaws/registries/) in the protected owner repository. A project keeps [.jaws/project.hcl](templates/gateway/.jaws/project.hcl) or its existing `.jaws/jaws.hcl` in its own repository. [Copy a template or migrate an existing checkout](templates/README.md). The versioned examples below retain their fixture paths for Go consumers.

## Documentation

| Author | Guide | Generated field reference |
| --- | --- | --- |
| Platform owner | [Register accounts and grant named operations and resources](docs/platform.md) | [Platform fields, grants and workload requirements](docs/reference/platform.md) |
| Workforce access administrator | [Grant workforce access by organization, OU or account](docs/platform.md#grant-workforce-access-to-aws-accounts) | [Account access fields](docs/reference/platform.md#access) |
| Account contact owner | [Manage AWS account contacts](docs/platform.md#manage-aws-account-contacts) | [Contact fields](docs/reference/platform.md#primary_contact) |
| Project team | [Request a bucket, publish a site, train a model and release a service](docs/project.md) | [Project resources and operation inputs](docs/reference/project.md) |

## Start with a site publication

A documentation team submits the directory containing its built site. The platform owner chooses the repository, site URL and ownership rules. The project's entire declaration fits in one file.

```hcl
contract_version = "0.17.0"
project          = "docs"

deployment "publish" {
  inputs = { directory = "site" }
}
```

The owner grants the operation under `application "publishing"` with `placement = "operator"`, a `projects.docs` entry, an exact repository, an empty environment set, a site and a publish binding. The project cannot redirect the destination. [Current examples](examples/placements) · [Earlier site example, 0.15.0](examples/platform/registries/projects.hcl)

## Platform registries

| Registry | What the platform owner sets |
| --- | --- |
| [Pipelines](examples/platform/registries/pipelines.hcl) | Each `pipeline` selects a built-in `workload` and lists delegated `project_inputs`. A service pipeline is a [template](examples/shared/registries/pipelines.hcl) of stages, steps and limits. |
| [Environments](examples/custom/registries/environments.hcl) | Stable logical names with workload, tooling or management kind. |
| [Applications](examples/shared/registries/applications.hcl) | Applications own the globally unique project entries. Each regional application orders active account references. Each project explicitly selects its permitted environment references and receives independent grants. |
| [Infrastructure](examples/platform/registries/infrastructure.hcl) | Each `infrastructure` names an offering. S3 offerings fix private visibility, versioning and retention. A static-site offering names its private origin offering. |
| [Sites](examples/platform/registries/sites.hcl) | Each `site` defines its URL and publisher ownership as exact keys, globs, or both. A private site also specifies its audience. |
| [Compute profiles](examples/platform/registries/profiles.hcl) | Each `profile` fixes an instance type, purchase option and runtime limit. The example trainer selects `gpu-small` through a delegated input. |
| [Accounts](examples/shared/registries/accounts.hcl) | Each `account` binds one physical ID and one required environment reference. An optional nested `access` block grants people or groups a permission set on that account. The examples use fictional IDs. |
| [Organizations](examples/platform/registries/organizations.hcl) | Place accounts in OUs and declare inherited `access` at the organization or OU level. |
| [Contacts](examples/platform/registries/contacts.hcl) | Declare reusable primary and alternate records for organization defaults, OU defaults and account overrides. |
| [Identities](examples/platform/registries/identities.hcl) | Optionally declare a native `managed_group` and its direct member usernames. Directory-owned groups can be used without a declaration. Each `approver` holds the public key that verifies a person's release approvals. |

The platform entry file loads each named registry from `registries/<name>.hcl` relative to itself. Each file contains its registry’s block kinds. The `contacts` registry carries both `primary_contact` and `alternate_contact`. A small platform can declare other registry kinds inline when it omits their registry from the list. Labels resolve across the complete platform. A project file declares its own resources and operations. [Platform entry file](examples/platform/platform.hcl)

## Project deployments and jobs in 0.15.0

A `deployment` updates an enrolled target. A `job` runs a bounded task and can produce durable output. In the forecast example, `job "train"` writes a candidate model. The team separately submits `deployment "release"` to promote a service image through dev and prod. Its `api-release` pipeline requires a smoke test, a 15-minute healthy period and production approval. A separate `release-status` deployment in that repository binds the production-only `status-release` pipeline to `forecast-status`. The handbook and public docs projects each select a publishing directory, with different site access policies set by the platform. [Forecast project](examples/projects/forecast.hcl) · [Staff handbook](examples/projects/handbook.hcl)

| Project block | Built-in workload kinds |
| --- | --- |
| `deployment` | `site-publish`, `private-site`, `container-service`, `databricks-workspace` |
| `job` | `private-mirror`, `dataset-import`, `run-publication`, `cpu-job`, `cpu-evaluation`, `gpu-training` |

## Upgrade from 0.14.0

Update both declaration headers to `0.15.0`. No other change is required, and a platform
written with literal values keeps the same normalized declaration. From this version the
platform entry file and its registry files may also define `locals`, use HCL expressions
and generate labeled blocks with `dynamic` blocks. Project declarations stay literal. [Expressions](docs/platform.md#share-values-with-locals-and-expressions) · [Expression fixtures](examples/expressions)

## Upgrade from 0.13.0

Update both declaration headers to `0.14.0`. In the account registry, add
`environment = "<label>"` to each account that an application or standalone project binds,
using the label it already serves, such as `environment = "prod"` for the account mapped as
`prod`. Leave it off accounts with no environment binding, such as tooling or management.
After the upgrade, binding an account under a label other than its declared environment,
or binding an account that declares none, is rejected before any write. Projects need no
other change. [Account registry](examples/platform/registries/accounts.hcl) · [Rejected bindings](examples/rejected/account-environment.hcl)

## Upgrade from 0.12.0

Update both declaration headers to `0.13.0`. On each managed static-site offering,
change `origin = "site-bucket"` to `origin = { uses = "site-bucket" }`. Remove `site_origin`
from the corresponding bucket offering. In each enrolled S3 grant, move the hosting-only
bucket offering from the direct `infrastructure` list into
`dependencies = { "public-static-site" = ["site-bucket"] }`. Keep the direct list for
each bucket the project may request itself. Existing projects can keep their single
hosting resource. Review both grants and quota limits with the enrolled owner.
[Implicit owner example](examples/managed-static-site/platform.hcl) · [Composed owner example](examples/managed-static-site/composed-platform.hcl)

## Upgrade from 0.11.0

Update the platform and repository version headers to `0.12.0` together. Rename each owner
project's `resource_grants` field to `infrastructure_grants`. Keep the kind keys, offering names,
environments, limits, allowed names, approval requirements and logical resource labels.
The `infrastructure.hcl` registry and the grant's `infrastructure` list keep their v0.11.0 names.
Existing publish deployments and their owner bindings carry forward. A managed site requires
an explicit owner hosting binding and grants. An existing site can continue publishing on its
current binding until an owner completes the managed hosting handoff.
[Tagged upgrade checks](tests/contract/test_upgrade.py) · [Managed hosting example](examples/managed-static-site)

## Upgrade from 0.10.0

Version 0.11.0 changes the platform vocabulary. In a working copy, update registry names and filenames together. Rename the corresponding blocks both inline and in registries, and rename each grant's offering list.

| 0.10.0 | 0.11.0 |
| --- | --- |
| `onboarding.hcl` with `onboarding "reports"` | `projects.hcl` with `project "reports"` |
| `resource_types.hcl` with `resource_type "private-bucket"` | `infrastructure.hcl` with `infrastructure "private-bucket"` |
| `resource_grants["s3-bucket"].resource_types` | `resource_grants["s3-bucket"].infrastructure` |

Set `contract_version = "0.11.0"` in both platform and repository declarations. Repository authors keep their `project = "reports"`, resources and operations. Go consumers pin the matching module, use the renamed paths in `examples.Files()` and decode the new platform map keys. The versioned schemas reject the old keywords under the new version. [Tagged migration tests](tests/contract/test_upgrade.py)

Direct environment mappings remain available. To group projects later, move shared account mappings into an application and give each project an explicit target list. Review resolved regions, accounts, inherited contacts, workforce access and grants before activation. Finish existing operations with their recorded bindings and keep the previous release available for recovery. [Application guide](docs/platform.md#group-projects-into-applications) · [Placement checks](tests/contract/test_applications.py)

## Upgrade from 0.9.0

Update the platform and project version fields to `"0.10.0"` together. Existing `owned_files` lists and project inputs keep their meaning. After recording the current deployment, a site with a dedicated publish directory can omit its exact list to use the whole-directory default or replace it with a narrower `owned_paths` list. [Site ownership](docs/platform.md#whole-directories-and-generated-asset-names) · [Upgrade checks](tests/contract/test_upgrade.py)

## Upgrade from 0.8.0

Update `contract_version` to `"0.9.0"` in the platform entry file and each project file together. Existing platform files with no contact declarations select no contact records after a version-only upgrade. Workforce placements and grants, directory group rosters, named operations, resource grants and project inputs carry over unchanged. Keep contact configuration optional and use an executor that supports the new version before activating it.

The v0.8.0 schema rejects contact declarations. To use the new interface, add the optional `contacts` registry or complete inline account overrides in the protected platform repository. Review all affected accounts as soon as a default is configured. A version update or declaration alone grants no permission to apply contact changes. [Contact semantics](docs/platform.md#manage-aws-account-contacts) · [Published-baseline comparison](tests/contract/test_upgrade.py)

## Upgrade from 0.7.0

For the 0.8.0 contract, update the platform and project version fields together. The `organizations` and `identities` registries and all nested `access` blocks are optional. A project only changes its version field. Its named operations, bucket grants and identities keep their existing meaning. The schema describes desired workforce access. Applying assignments requires separate owner authorization and an executor that supports this capability.

Keep any existing access manager authoritative while reviewing an adoption. Compare directory identities, physical accounts, permission-set ARNs, effective policies, session lengths and existing assignments before ownership changes. Preserve management-account access and independent recovery. [Scope and adoption rules](docs/platform.md#grant-workforce-access-to-aws-accounts)

## Upgrade from 0.6.0

Version 0.7.0 moves job and deployment pipeline selection into platform-owned named grants, tightens service routes and requires one environment label per physical workload account across the platform. Keep the deployed consumer and protected policy revision available for existing operations and owner recovery while preparing the upgrade.

1. Validate the original platform and project files with their matching released consumer. Inventory each project's jobs and deployments by exact name, kind and `uses`. Prepare working copies for the upgrade.
2. Run the candidate consumer's read-only upgrade check against the complete platform. Review every conflicting AWS account ID and all of its project, environment and alias assignments, including unused bindings. Review custom service target names and routes that end at staging or run out of order.
3. For each conflict, rebind the stage to a distinct account. Alternatively, explicitly retire a binding once the owner verifies it is unused by grants, workloads and recovery. Keep existing resources, versions, state and independent recovery access in their original accounts. A configuration edit neither moves data nor migrates an active deployment.
4. Map any custom service target to the intended `dev`, `stage` or `prod` stage. Update the pipeline and enrollment together and preserve the target's gates. Standalone resource grants may use custom environment labels under the same physical-account isolation rule.
5. For each operation the owner still authorizes, add a named grant under `jobs` or `deployments` and review its pipeline and destination. For container deployments, supply the intended installed service. A flat pipeline list cannot establish an operation name or service identity.
6. Compare every original operation's `uses` with its proposed grant. Review missing operations, changed pipelines, sites, services or routes before removing project job/deployment `uses` and the enrollment's flat `pipelines` list. Resource `uses` still selects the offered resource type. Preserve the pinned binary, configuration, plans and recovery records for existing work.
7. Validate the platform and project copies together with `contract_version = "0.7.0"` in the platform entry file and every project file. Registry fragments inherit the platform version. Verify every site, resource grant, account and release route before activating a consumer that supports 0.7.0. A conflicting binding blocks activation.

In the 0.6.0 example, `reports.dev`, `reports.stage`, `forecast.dev` and `cost-reports.dev` all resolve to `222222222222`. The candidate binds `reports.stage` to `staging` in `444444444444`. The reports grant still permits buckets in dev and prod, with approval required in prod. The storage-only reports project updates its version field and keeps its resource declaration. The docs project removes `uses = "public-site"` from `deployment "publish"` after its owner approves `deployments.publish.pipeline = "public-site"` and checks the site binding. [Enrollment example](examples/platform/registries/projects.hcl) · [Cross-project collision](examples/rejected/stage-account-alias.hcl) · [Tagged-fixture upgrade tests](tests/contract/test_upgrade.py)

Keep any existing `name_prefix` on onboarding. The `cost-reports` project keeps its owner-selected `finance` prefix, bucket grant and project declaration. Older consumers and in-flight operations keep their recorded names, state and recovery locations. [Project naming](docs/platform.md#choose-a-project-wide-resource-name-prefix)

## Upgrade from 0.5.0

Use the same [named-operation and account migration](#upgrade-from-060) with your 0.5.0 consumer and original HCL. In the tagged example, the shared development account has three affected bindings. Version 0.5.0 predates the optional project name prefix. Compare newly proposed names with installed bindings before allocating resources. A retained or in-flight resource must stay reachable using its recorded identity and recovery access. [Naming changes introduced in 0.6.0](https://github.com/Jaws-Platform/contract/blob/v0.6.0/README.md#upgrade-from-050)

Owners upgrading from 0.4.0 should also review the [0.5.0 migration](https://github.com/Jaws-Platform/contract/blob/v0.5.0/README.md#upgrade-from-040). Older consumers must reject an unsupported version before any write, including a quota reservation. [Platform apply checks](docs/platform.md#what-the-trusted-provisioner-must-check)

## Implementing the contract

The two JSON Schemas describe normalized HCL. A one-label block becomes a map entry keyed by its label. Field names and identifiers are case-sensitive. Declarations normalize to strings, integers, booleans, lists and objects. Readers reject duplicate definitions and unsupported versions. Project declarations, `contract_version` and `registries` accept literal values only. From 0.15.0 a platform reader evaluates the [supported expressions](docs/platform.md#share-values-with-locals-and-expressions) before it applies the schema, and must produce [the expected normalized declaration](examples/expressions/expected.json) from [the expression fixtures](examples/expressions) and deny each [rejected file](examples/expressions/rejected/errors.json). [Platform schema](schema/platform.schema.json) · [Project schema](schema/project.schema.json)

Go consumers pin the released `github.com/Jaws-Platform/contract` module that matches their supported interface. The module embeds the two schema files at build time. Read either one by filename from `contract.Schemas()`.

```go
package validator

import (
	"io/fs"

	"github.com/Jaws-Platform/contract"
)

func platformSchema() ([]byte, error) {
	return fs.ReadFile(contract.Schemas(), "platform.schema.json")
}
```

The project schema is available as `project.schema.json` in the same filesystem. Tools and tests can import `github.com/Jaws-Platform/contract/examples` separately and read tested HCL such as `projects/docs.hcl` from `examples.Files()`. Other languages can read the JSON files directly from `schema/` in the chosen contract revision.

After decoding, an executor checks the trusted caller's repository binding, the named grant for the exact operation kind and label, its target and delegated inputs. It enforces platform policy and checks its own workload support before starting work. Schema validation alone cannot authorize a deployment. `contract_version` identifies the interface version. The customer's platform policy has a separate revision. [Conformance checks and contributor setup](CONTRIBUTING.md)
