[![JAWS](https://raw.githubusercontent.com/Jaws-Platform/jaws-branding/main/assets/banner/jaws-readme-banner.png)](https://github.com/Jaws-Platform)

# contract

[![GitHub release](https://img.shields.io/github/v/release/Jaws-Platform/contract?label=release)](https://github.com/Jaws-Platform/contract/releases/latest)
[![CI](https://github.com/Jaws-Platform/contract/actions/workflows/ci.yml/badge.svg?event=pull_request)](https://github.com/Jaws-Platform/contract/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Jaws-Platform/contract/blob/main/LICENSE)

The JAWS contract defines two HCL interfaces that share one version. A platform owner grants pipelines and resource offerings to enrolled repositories. A project team uses its grants to submit deployments and jobs or request private storage.

## Documentation

| Author | Guide | Generated field reference |
| --- | --- | --- |
| Platform owner | [Register accounts and grant pipelines and resources](docs/platform.md) | [Platform fields, grants and workload requirements](docs/reference/platform.md) |
| Project team | [Request a bucket, publish a site, train a model and release a service](docs/project.md) | [Project resources and operation inputs](docs/reference/project.md) |

## Start with a site publication

A documentation team submits the directory containing its built site. The platform owner chooses the repository, site URL and exact files the publisher owns. The project's entire declaration fits in one file.

```hcl
contract_version = "0.6.0"
project          = "docs"

deployment "publish" {
  uses   = "public-site"
  inputs = { directory = "site" }
}
```

Follow `public-site` to its pipeline, then find `docs` in onboarding. It points to `site "product-docs"`, which owns `index.html` and `assets/site.css`. A build that contains an unowned key must report a conflict. An unowned file missing from a build stays in place. A project that supplies `inputs.site` to redirect publication to the staff handbook must be rejected. [Project declaration](examples/projects/docs.hcl) · [Pipelines](examples/platform/registries/pipelines.hcl) · [Onboarding](examples/platform/registries/onboarding.hcl) · [Sites](examples/platform/registries/sites.hcl) · [Rejected example](examples/rejected/retarget.hcl)

## Platform registries

| Registry | What the platform owner sets |
| --- | --- |
| [Pipelines](examples/platform/registries/pipelines.hcl) | Each `pipeline` selects a built-in `workload`, lists delegated `project_inputs` and defines policy such as release gates. |
| [Onboarding](examples/platform/registries/onboarding.hcl) | Each `onboarding` identifies the project's repository by its full HTTPS URL. It grants pipelines and can grant resource offerings by built-in kind, bind a site, register image sources and environment accounts, or choose a project-wide resource name prefix. |
| [Resource types](examples/platform/registries/resource_types.hcl) | Each `resource_type` names an offering. The `private-bucket` offering fixes private visibility, versioning and retention. |
| [Sites](examples/platform/registries/sites.hcl) | Each `site` defines its URL and exact publisher-owned files. A private site also specifies its audience. |
| [Compute profiles](examples/platform/registries/profiles.hcl) | Each `profile` fixes an instance type, purchase option and runtime limit. The example trainer selects `gpu-small` through a delegated input. |
| [Accounts](examples/platform/registries/accounts.hcl) | Each `account` gives an existing AWS account a local alias for tooling or an environment. The examples use fictional IDs. |

The platform entry file loads each named registry from `registries/<name>.hcl` relative to itself. Each file contains only its registry's block kind. A small platform can declare a kind inline if it omits that registry from the list. Labels resolve across the complete platform. A project file declares its own resources and operations. [Platform entry file](examples/platform/platform.hcl)

## Project deployments and jobs

A `deployment` updates an enrolled target. A `job` runs a bounded task and can produce durable output. In the forecast example, `job "train"` writes a candidate model. The team separately submits `deployment "release"` to promote a service image through dev and prod. The platform requires a smoke test, a 15-minute healthy period and production approval. The handbook and public docs projects each select a publishing directory, with different site access policies set by the platform. [Forecast project](examples/projects/forecast.hcl) · [Staff handbook](examples/projects/handbook.hcl)

| Project block | Built-in workload kinds |
| --- | --- |
| `deployment` | `site-publish`, `private-site`, `container-service`, `databricks-workspace` |
| `job` | `private-mirror`, `dataset-import`, `run-publication`, `cpu-job`, `cpu-evaluation`, `gpu-training` |

## Upgrade from 0.5.0

Upgrade to a consumer supporting 0.6.0, then set `contract_version = "0.6.0"` in both the platform and project files. Registry fragments inherit the platform version. Existing grants and resource declarations carry forward. A 0.5.0 reader rejects `name_prefix` on onboarding even if the document declares the old version.

By default, the next allocation starts from its logical name. Set `name_prefix = "finance"` on one project's onboarding to start new physical names with `finance-` in all its environments. Existing and in-flight bindings retain their recorded physical names and recovery locations. Check that the provisioner and independent recovery role can access those bindings and the newly reviewed destinations and state locations. [Platform naming examples](docs/platform.md#choose-a-project-wide-resource-name-prefix) · [Upgrade conformance](tests/contract/test_upgrade.py)

## Upgrade from 0.4.0

Use a consumer that supports contract 0.5.0 and change `contract_version = "0.4.0"` to `contract_version = "0.5.0"` in the platform entry file and each project file. Registry fragments inherit the platform version.

| Existing declaration | Result after the version update |
| --- | --- |
| Deployment-only project | The same operation selects the same pipeline, target, inputs and release policy. |
| Job-only project | The same job selects the same pipeline, inputs and data-access policy. |
| Enrollment with existing pipeline, site or data grants | Those grants keep their scope. Bucket creation requires a separate `resource_grants["s3-bucket"]` entry. |

An older consumer must reject an unsupported version or restriction before any write, including a quota reservation. For example, a 0.4.0 reader must reject a platform that includes `resource_grants`, even if its version field still says 0.4.0. An executor that accepts the syntax must also enforce every applicable restriction before allowing a change. [Platform apply checks](docs/platform.md#what-the-trusted-provisioner-must-check)

## Implementing the contract

The two JSON Schemas describe normalized HCL. A one-label block becomes a map entry keyed by its label. Field names and identifiers are case-sensitive. Declarations use literal strings, integers, booleans, lists and objects. Readers reject duplicate definitions, unsupported versions, interpolations and computed expressions. [Platform schema](schema/platform.schema.json) · [Project schema](schema/project.schema.json)

Go consumers of this contract pin `github.com/Jaws-Platform/contract v0.6.0` in their `go.mod`. The module embeds the two schema files at build time. Read either one by filename from `contract.Schemas()`.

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

After decoding, an executor checks the trusted caller's repository binding, pipeline grants, operation kind and delegated inputs. It enforces platform policy and checks its own workload support before starting work. Schema validation alone cannot authorize a deployment. `contract_version` identifies the interface version. The customer's platform policy has a separate revision. [Conformance checks and contributor setup](CONTRIBUTING.md)
