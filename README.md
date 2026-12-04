[![JAWS](https://raw.githubusercontent.com/Jaws-Platform/jaws-branding/main/assets/banner/jaws-readme-banner.png)](https://github.com/Jaws-Platform)

# contract

[![GitHub release](https://img.shields.io/github/v/release/Jaws-Platform/contract?label=release)](https://github.com/Jaws-Platform/contract/releases/latest)
[![CI](https://github.com/Jaws-Platform/contract/actions/workflows/ci.yml/badge.svg?event=pull_request)](https://github.com/Jaws-Platform/contract/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Jaws-Platform/contract/blob/main/LICENSE)

The JAWS contract defines the HCL interfaces a platform owner uses to offer pipelines and a project team uses to submit deployments and jobs. The two interfaces share one contract version.

## Documentation

| Author | Guide | Generated field reference |
| --- | --- | --- |
| Platform owner | [Register accounts, grant pipelines and bind targets](docs/platform.md) | [Platform fields and workload requirements](docs/reference/platform.md) |
| Project team | [Publish a site, train a model and release a service](docs/project.md) | [Project fields and operation inputs](docs/reference/project.md) |

## Start with a site publication

A documentation team submits the directory containing its built site. The platform owner chooses the repository, site URL and exact files the publisher owns. The project's entire declaration fits in one file.

```hcl
contract_version = "0.4.0"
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
| [Onboarding](examples/platform/registries/onboarding.hcl) | Each `onboarding` identifies the project's repository by its full HTTPS URL and grants pipelines. It can also bind a site, image sources or environment accounts. |
| [Sites](examples/platform/registries/sites.hcl) | Each `site` defines its URL and exact publisher-owned files. A private site also specifies its audience. |
| [Compute profiles](examples/platform/registries/profiles.hcl) | Each `profile` fixes an instance type, purchase option and runtime limit. The example trainer selects `gpu-small` through a delegated input. |
| [Accounts](examples/platform/registries/accounts.hcl) | Each `account` gives an existing AWS account a local alias for tooling or an environment. The examples use fictional IDs. |

The platform entry file loads each named registry from `registries/<name>.hcl` relative to itself. Each file contains only its registry's block kind. A small platform can declare a kind inline if it omits that registry from the list. Labels resolve across the complete platform. A project file declares only its own operations. [Platform entry file](examples/platform/platform.hcl)

## Project deployments and jobs

A `deployment` updates an enrolled target. A `job` runs a bounded task and can produce durable output. In the forecast example, `job "train"` writes a candidate model. The team separately submits `deployment "release"` to promote a service image through dev and prod. The platform requires a smoke test, a 15-minute healthy period and production approval. The handbook and public docs projects each select a publishing directory, with different site access policies set by the platform. [Forecast project](examples/projects/forecast.hcl) · [Staff handbook](examples/projects/handbook.hcl)

| Project block | Built-in workload kinds |
| --- | --- |
| `deployment` | `site-publish`, `private-site`, `container-service`, `databricks-workspace` |
| `job` | `private-mirror`, `dataset-import`, `run-publication`, `cpu-job`, `cpu-evaluation`, `gpu-training` |

## Implementing the contract

The two JSON Schemas describe normalized HCL. A one-label block becomes a map entry keyed by its label. Field names and identifiers are case-sensitive. Declarations use literal strings, integers, booleans, lists and objects. Readers reject duplicate definitions, unsupported versions, interpolations and computed expressions. [Platform schema](schema/platform.schema.json) · [Project schema](schema/project.schema.json)

Go consumers pin `github.com/Jaws-Platform/contract` in their `go.mod`. The module embeds the two schema files at build time. Read either one by filename from `contract.Schemas()`.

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
