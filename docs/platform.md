# Platform guide

A platform owner decides which operations a project may request. The examples cover publishing public documentation, declaring a staff-only handbook, and granting a forecast team independent training and service-release pipelines.

## Register accounts and load the platform

Start with the platform entry file in your protected platform repository. Each registry name loads a sibling file under `registries/`. In the example, `tooling`, `development` and `production` name existing accounts. The registry uses fictional IDs. [Entry file](../examples/platform/platform.hcl) · [Account registry](../examples/platform/registries/accounts.hcl)

<!-- example: platform/platform.hcl -->
```hcl
contract_version = "0.4.0"
tooling_account  = "tooling"
registries       = ["accounts", "pipelines", "profiles", "sites", "onboarding"]
```
<!-- end example -->

## Identify each project's repository

Use the full HTTPS repository URL. On GitHub.com the path contains the owner and repository name. On GitLab.com and GitLab Self-Managed the path can include groups and nested subgroups. GitLab operates GitLab.com. With GitLab Self-Managed, use the hostname of your organization's installation. The project declaration refers to its enrollment by the block label, such as `docs`. [Tested onboarding registry](../examples/platform/registries/onboarding.hcl)

<!-- example: platform/registries/onboarding.hcl -->
```hcl
# GitHub.com uses an owner and repository name. This project can publish
# built documentation to the public product-docs site.
onboarding "docs" {
  repository = "https://github.com/example-org/product-docs"
  pipelines  = ["public-site"]
  site       = "product-docs"
}

# GitLab.com hosts this repository under the example-org group. The staff-site
# pipeline targets a handbook whose site declaration limits its audience to staff.
onboarding "handbook" {
  repository = "https://gitlab.com/example-org/staff-handbook"
  pipelines  = ["staff-site"]
  site       = "staff-handbook"
}

# The company runs GitLab Self-Managed at git.example.com. The repository
# lives in the engineering group and ml subgroup. GPU training is independent
# of API releases, which use the mapped accounts and approved image source.
onboarding "forecast" {
  repository    = "https://git.example.com/engineering/ml/forecast-service"
  pipelines     = ["model-training", "api-release"]
  environments  = { dev = "development", prod = "production" }
  image_sources = ["forecast-images"]
}
```
<!-- end example -->

The platform chooses workload grants independently of the Git host. For example, to publish public docs from GitLab.com, grant that project `public-site` and bind its own site. The handbook is staff-only because the platform selected `staff-site` and configured the site's `staff` audience. [Site registry](../examples/platform/registries/sites.hcl)

**Execution support.** Core with contract 0.4.0 can validate all three enrollments. Its `preview` and `publish` commands support the public static-site workflow. The private-site, GPU-training and container-service examples describe platform policy for future execution. Your CI integration handles checkout, authenticates the submitting job and obtains its deployment credentials. [Core CLI](https://github.com/Jaws-Platform/core#readme)

Supply the enrolled URL exactly, including path case, any port and any `.git` suffix. Omit credentials, query strings, fragments and a trailing slash.

**Upgrading from 0.3.0.** For an enrollment that specified `organization = "example-org"` and `repository = "product-docs"` on GitHub, replace those two fields with `repository = "https://github.com/example-org/product-docs"`. Use the actual host and full repository path for each enrollment. Set `contract_version = "0.4.0"` in the platform entry file and each project file, and use an executor that supports that version.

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

For the same repository, `api-release` declares an acceptance test after the dev deployment, 15 minutes of healthy operation and approval before deployment to prod. The `forecast` onboarding maps the stage names to accounts and grants use of the approved image source. The project declares its release independently of its training job. [Release stages](../examples/platform/registries/pipelines.hcl) · [Environment bindings](../examples/platform/registries/onboarding.hcl)

Look up each registry field, conditional pipeline requirement and gate form in the [platform field reference](reference/platform.md).
