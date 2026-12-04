# Project guide

Keep your project declaration alongside the code it describes. Set `project` to the label the platform owner assigned in `onboarding`, such as `docs`. The platform owner maintains the repository URL in that enrollment. The `uses` field selects a pipeline the platform has granted to your project. The operation label, such as `publish`, is the name your team gives that operation. [Platform onboarding](platform.md#identify-each-projects-repository)

## Publish the docs site

The documentation team supplies the directory inside its build artifact. The platform binds the repository to the URL and the file ownership list. [Tested docs project](../examples/projects/docs.hcl) · [Platform setup](platform.md#give-a-repository-its-site)

<!-- example: projects/docs.hcl -->
```hcl
contract_version = "0.4.0"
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
contract_version = "0.4.0"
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
