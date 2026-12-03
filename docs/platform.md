# Platform guide

A platform owner decides which operations a repository may request and which settings belong to the platform. This example lets a docs team publish pages at an existing site and a forecast team train a model and release a service independently.

## Register accounts and load the platform

Start with the platform entry file in your protected platform repository. Each registry name loads a sibling file under `registries/`. In the example, `tooling`, `development` and `production` name existing accounts. The registry uses fictional IDs. [Entry file](../examples/platform/platform.hcl) · [Account registry](../examples/platform/registries/accounts.hcl)

<!-- example: platform/platform.hcl -->
```hcl
contract_version = "0.3.0"
tooling_account  = "tooling"
registries       = ["accounts", "pipelines", "profiles", "sites", "onboarding"]
```
<!-- end example -->

## Give a repository its site

1. Define the site URL and list the exact files the publisher owns. Here, `product-docs` owns `index.html` and `assets/site.css`. The staff handbook has its own site and audience. [Site registry](../examples/platform/registries/sites.hcl)
2. Offer the `public-site` pipeline with the built-in `site-publish` workload. Its only delegated input is `directory`. [Pipeline registry](../examples/platform/registries/pipelines.hcl)
3. Grant `example-org/product-docs` that pipeline in `onboarding "docs"` and bind it to `site = "product-docs"`. A second onboarding grants the handbook repository its private pipeline. [Onboarding registry](../examples/platform/registries/onboarding.hcl)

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
