# Project guide

Keep your project declaration alongside the code it describes. Set `project` to the label the platform owner assigned in `onboarding`, such as `docs`. The platform owner maintains the repository URL in that enrollment. In a deployment or job, `uses` selects a granted pipeline. In a resource, it selects a granted offering. Each block's label is the name your team gives that operation or resource. [Platform onboarding](platform.md#identify-each-projects-repository)

## Request a private bucket

The reports team needs storage before it has a deployment or job. Its entire declaration names one resource, the offering and the target environment. The logical name `results` identifies this request across retries. [Tested storage-only project](../examples/projects/reports.hcl) · [Platform grant](platform.md#grant-a-private-bucket)

<!-- example: projects/reports.hcl -->
```hcl
contract_version = "0.6.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
```
<!-- end example -->

The `reports` enrollment requests `results` as its first physical name. The `cost-reports` team writes the same resource block and its platform sets `name_prefix = "finance"`, so its preview requests `finance-results` first. Both grants allow the same declaration in dev or prod. Project authors select the logical label, offering and granted environment. Only the platform can set the naming prefix. The executor selects any collision suffix and shows the exact proposed name for review. [Cost reports declaration](../examples/projects/cost-reports.hcl) · [Platform naming examples](platform.md#choose-a-project-wide-resource-name-prefix)

Preview shows the resolved target, private visibility, enabled versioning, intended access and current usage. The reports grant allows `results` in prod and requires platform approval for that environment. Preview and approval reserve no capacity. Another qualifying request can take the last slot before this apply. After readiness, use the returned data identity and allowed prefix. The binding includes the physical bucket location.

| Rejected declaration | Reason |
| --- | --- |
| The forecast project requests the offering. | Its existing pipelines and enrolled environments give it no bucket grant. [Absent grant](../examples/rejected/bucket-absent-grant.hcl) |
| The reports project selects an environment outside the grant. | The owner must grant the environment for this kind even when onboarding maps it to an account. [Ungranted environment](../examples/rejected/bucket-environment.hcl) |
| The reports project names the resource `Results`. | The allowed label `results` is case-sensitive. Spare capacity cannot authorize another name. [Ungranted name](../examples/rejected/bucket-name.hcl) |
| The project sets `versioning` on the resource. | The only resource fields are `uses` and `environment`. Even `versioning = true` is a schema error. [Versioning override](../examples/rejected/bucket-versioning.hcl) |

Removing the declaration leaves the bucket, its stored versions and its quota slot with the project. Renaming the block does not transfer ownership. Existing data access follows its own grants. An owner must explicitly authorize a transfer, adoption or destruction. [Retention and recovery](platform.md#what-the-trusted-provisioner-must-check)

## Publish the docs site

The documentation team supplies the directory inside its build artifact. The platform binds the repository to the URL and the file ownership list. [Tested docs project](../examples/projects/docs.hcl) · [Platform setup](platform.md#give-a-repository-its-site)

<!-- example: projects/docs.hcl -->
```hcl
contract_version = "0.6.0"
project          = "docs"

deployment "publish" {
  uses   = "public-site"
  inputs = { directory = "site" }
}
```
<!-- end example -->

The handbook team uses the same `deployment "publish"` label with the `staff-site` pipeline and its own `dist` directory. In the rejected example, the docs team tries to pass `site = "staff-handbook"` as an input. That field is absent from the public pipeline’s delegated inputs, so the operation fails the platform policy check. [Handbook project](../examples/projects/handbook.hcl) · [Rejected site override](../examples/rejected/retarget.hcl)

## Train a model and release a service

The forecast team declares two operations. Submitting `train` requests a bounded job using an approved compute profile, dataset and output. Submitting `release` requests an update to the enrolled service using the platform’s promotion route. A completed training run leaves the running service in place until the team submits a release. [Tested forecast project](../examples/projects/forecast.hcl)

<!-- example: projects/forecast.hcl -->
```hcl
contract_version = "0.6.0"
project          = "forecast"

job "train" {
  uses = "model-training"
  inputs = {
    profile    = "gpu-small"
    entrypoint = "scripts/train.py"
    dataset    = "forecast/training-data"
    output     = "forecast/models"
  }
}

deployment "release" {
  uses   = "api-release"
  inputs = { acceptance_test = "tests/smoke.sh" }
}
```
<!-- end example -->

When a declaration is rejected, check the repository’s onboarding, the referenced pipeline’s workload kind and its delegated input names and values. The schema describes the structure of `inputs`. The chosen pipeline determines which entries the project must supply. [Onboarding](../examples/platform/registries/onboarding.hcl) · [Pipelines](../examples/platform/registries/pipelines.hcl) · [Project field reference](reference/project.md)

For a 0.5.0 project, update only `contract_version` to `"0.6.0"` when the platform upgrades. The resource and operation blocks keep their existing fields. [Upgrade from 0.5.0](../README.md#upgrade-from-050)
