# Project guide

Contract 0.20.0 adds [GPU training and restore qualification](gpu.md). To adopt it, update the platform and project headers together. When upgrading from 0.19.0, existing workloads need no other changes.

Keep one [project declaration](../templates/gateway/.jaws/project.hcl) in the repository root’s `.jaws/` directory. Use `project.hcl` for a new project or keep an existing `jaws.hcl` basename. Keep application paths relative to their original source or build root. [Layout and migration](../templates/README.md) Set `project` to the stable key in the owner’s application `projects` map, such as `docs`. The platform owner maintains the repository URL in that enrollment. In a deployment or job, use the exact kind and label granted by the platform. Supply only the pipeline's delegated inputs. An operation with no delegated inputs may have an empty body. In a resource block, your team chooses a logical resource name and `uses` selects a granted offering. [Platform projects](platform.md#upgrade-from-0150)

Account contacts belong to the platform owner. Project HCL cannot set contact records, select defaults or opt an account out of contact management. [Rejected project declaration](../examples/rejected/account-contacts.hcl)

For a platform upgrading from 0.14.0, update your version to 0.15.0 together with the owner. Project declarations need no other change, and they stay literal: expressions are a platform feature. An application-bound project uses the same repository syntax as a standalone project. The owner controls its AWS region and available environments. [Application example](../examples/applications/project.hcl) · [Migration guide](../README.md#upgrade-from-0140)


From 0.16.0, keep the assigned project ID and literal values. From 0.22.0 a service deployment [writes out its pipeline](#write-out-a-service-pipeline) in place of `inputs`. Other deployments and jobs are unchanged. Update the header with your platform owner. See the [application migration guide](platform.md#upgrade-from-0150) for current examples. Older examples retain their original version.

## Request a private bucket

The reports team needs storage before it has a deployment or job. Its entire declaration names one resource, the offering and the target environment. The logical name `results` identifies this request across retries. [Tested storage-only project](../examples/projects/reports.hcl) · [Platform grant](platform.md#grant-a-private-bucket)

<!-- example: projects/reports.hcl -->
```hcl
contract_version = "0.15.0"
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
| The forecast project requests the offering. | Its named jobs, deployments and enrolled environments give it no bucket grant. [Absent grant](../examples/rejected/bucket-absent-grant.hcl) |
| The reports project selects an environment outside the grant. | The owner must grant the environment for this kind even when the project maps it to an account. [Ungranted environment](../examples/rejected/bucket-environment.hcl) |
| The reports project names the resource `Results`. | The allowed label `results` is case-sensitive. Spare capacity cannot authorize another name. [Ungranted name](../examples/rejected/bucket-name.hcl) |
| The project sets `versioning` on the resource. | The only resource fields are `uses` and `environment`. Even `versioning = true` is a schema error. [Versioning override](../examples/rejected/bucket-versioning.hcl) |

Removing the declaration leaves the bucket, its stored versions and its quota slot with the project. Renaming the block does not transfer ownership. Existing data access follows its own grants. An owner must explicitly authorize a transfer, adoption or destruction. [Retention and recovery](platform.md#what-the-trusted-provisioner-must-check)

## Publish the docs site

The documentation team supplies the directory inside its build artifact. The platform binds the repository to the URL and the file ownership list. [Tested docs project](../examples/projects/docs.hcl) · [Platform setup](platform.md#give-a-repository-its-site)

<!-- example: projects/docs.hcl -->
```hcl
contract_version = "0.15.0"
project          = "docs"

deployment "publish" {
  inputs = { directory = "site" }
}
```
<!-- end example -->

The handbook team uses the same `deployment "publish"` label with the `staff-site` pipeline and its own `dist` directory. In the rejected example, the docs team tries to pass `site = "staff-handbook"` as an input. That field is absent from the public pipeline’s delegated inputs, so the operation fails the platform policy check. [Handbook project](../examples/projects/handbook.hcl) · [Rejected site override](../examples/rejected/retarget.hcl)

## Train a model and release a service

The forecast team declares a training job and two deployments. Submitting `train` requests a bounded job using an approved compute profile, dataset and output. Submitting `release` requests an update to the enrolled service using the platform’s promotion route. The independent status service has its own `release-status` grant with no project inputs. A completed training job supplies no deployment authority. [Tested forecast project](../examples/projects/forecast.hcl) · [Rejected pipeline override](../examples/rejected/service-pipeline.hcl) · [Rejected target override](../examples/rejected/service-retarget.hcl)

<!-- example: projects/forecast.hcl -->
```hcl
contract_version = "0.15.0"
project          = "forecast"

job "train" {
  inputs = {
    profile    = "gpu-small"
    entrypoint = "scripts/train.py"
    dataset    = "forecast/training-data"
    output     = "forecast/models"
  }
}

deployment "release" {
  inputs = { acceptance_test = "tests/smoke.sh" }
}

deployment "release-status" {}
```
<!-- end example -->

That example uses Contract 0.15.0. From 0.22.0 a service deployment writes out its pipeline, as below.

## Write out a service pipeline

A service deployment shows the whole pipeline it runs: the build, each stage, and the values you chose. Your platform owner wrote the same pipeline as a template with limits. [Platform side](platform.md#define-a-service-pipeline)

<!-- example: shared/requests/catalog-api.hcl -->
```hcl
contract_version = "0.22.0"
project          = "catalog-api"

deployment "release" {
  pipeline = "service-release"

  build {
    dockerfile = "Dockerfile"
    check      = "image" # the command named in the image's label
  }

  stage "dev" {
    check = "image" # the same command, in the deployed container
  }

  stage "prod" {
    approval    = "platform-owner" # before the deploy
    healthy_for = "5m"             # after the deploy
  }
}
```
<!-- end example -->

Every stage deploys. Around the deploy the steps run in one fixed order: approval, deploy, check, healthy_for. The file fits when:

1. `pipeline` is the name the owner bound to this deployment. It is checked, and it selects nothing.
2. The stages are the template's stages, in the template's order.
3. Every step and value in the template is written. There are no defaults.
4. Nothing is written that the template lacks.
5. Every value is inside its limit.

No released component makes this check yet. A reader that does names the field and the template's rule, as in these messages. [All shared cases](../examples/pipelines/cases.json)

```text
stage.prod.healthy_for: "2m" is below the template's range, 5m to 30m
stage.prod: missing step "approval"; the template requires "platform-owner"
```

Your owner can publish your template for you to keep beside this file as `.jaws/pipeline.hcl`. It shows your limits and lets your CI reject a bad value early. It grants nothing. Once a Beacon release that runs pipelines is installed, Beacon checks each release against the owner's template. [Published copy](../examples/shared/requests/catalog-api.pipeline.hcl)

The check is one command that knows your service. Name it in the Dockerfile and exit nonzero when something is wrong. The platform handles isolation, time limits and records. [Image checks](image-check.md)

```dockerfile
LABEL io.github.jaws-platform.check.v1='["/app/check","--offline"]'
```

## When a declaration is rejected

Check the repository’s project registration, the referenced pipeline’s workload kind and its delegated input names and values. The schema describes the structure of `inputs`. The chosen pipeline determines which entries the project must supply. [Projects](../examples/platform/registries/projects.hcl) · [Pipelines](../examples/platform/registries/pipelines.hcl) · [Project field reference](reference/project.md)

When upgrading from 0.5.0 or 0.6.0 to 0.7.0, compare each old job or deployment `uses` value with the owner's new grant before removing that field. Preserve resource `uses` and coordinate any resource environment rename with the owner. The owner sets the entire release route and its gates on the pipeline. A project cannot add, skip or reorder stages. The candidate 0.8.0 adds workforce grants to the platform interface. A 0.7.0 project updates its version field when its platform adopts a compatible consumer. [Upgrade guide](../README.md#upgrade-from-070)


## Request managed public hosting

Add a resource that selects the granted site offering and environment. The owner sets the logical
site binding and hostname. Core admits one hosting slot and one S3 slot for the dedicated private,
versioned origin. Provisioning can finish before the first build. After Core verifies readiness,
publish your built directory through the existing deployment.

```hcl
resource "web" {
  uses        = "public-static-site"
  environment = "prod"
}

deployment "publish" {
  inputs = { directory = "site" }
}
```

The same declaration represents an existing site after the owner adopts it. An existing publisher
can continue to use its approved destination while the owner prepares the handoff.
[Complete project declaration](../examples/managed-static-site/project.hcl) · [Owner example](../examples/managed-static-site/platform.hcl)


### Compose the origin explicitly

The one-resource form uses the default origin chosen by the owner. To select a separately
granted bucket in the same project and environment, use an unquoted traversal.

```hcl
resource "content" {
  uses        = "site-bucket"
  environment = "prod"
}

resource "web" {
  uses        = "public-static-site"
  environment = "prod"
  origin      = resource.content.origin
}
```

The bucket uses one S3 slot and the site uses one hosting slot. A ready compatible bucket
keeps its original S3 slot when attached. The owner reviews the exact portion of the
bucket eligible for public serving.
[Composed declaration](../examples/managed-static-site/composed-project.hcl)

## Publish a container image

Request the repository first, then name it in the publish job. The gateway team declares a public repository, a private one for intermediate builds, and one job. [Tested image project](../examples/images/requests/gateway.hcl) · [Platform grant](platform.md#offer-image-repositories-and-publishing)

<!-- example: images/requests/gateway.hcl -->
```hcl
contract_version = "0.22.0"
project          = "gateway"

resource "gateway" {
  uses        = "public-image"
  environment = "prod"
}

resource "gateway-builds" {
  uses        = "private-image"
  environment = "prod"
  keep_images = 20
}

job "publish" {
  inputs = { repository = "gateway" }
}
```
<!-- end example -->

`uses` selects a granted offering, which fixes whether the repository is public or private. `keep_images` keeps that many of the newest images and expires the rest. Omit it to keep every image. It applies to image repositories only.

The `repository` input names one of your own `resource` labels, or a list of them. After the owner applies the request, the returned binding gives the registry address and the role your workflow assumes from the owner's chosen GitHub environment. The job cannot push to a repository another project declared.
