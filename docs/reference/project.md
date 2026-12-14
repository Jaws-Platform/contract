# Project field reference

Contract 0.22.0. Generated from the [project schema](../../schema/project.schema.json).

Named HCL blocks appear as maps keyed by their label, except `stage` blocks, which are a list in written order with each label as `name`. Required fields apply within their containing object. The platform and project guides explain the checks that span declarations.

## Top-level fields

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `contract_version` | yes | `"0.22.0"` | Version of the shared platform and project interface. |
| `project` | yes | [name](#name) | Project ID assigned by the application owner. |
| `deployment` | no | map from [name](#name) to [deployment](#deployment) | Named operation that updates an enrolled target. |
| `job` | no | map from [name](#name) to [operation](#operation) | Named operation that runs bounded work. |
| `resource` | no | map from [name](#name) to [resource](#resource) | A requested resource keyed by its stable, case-sensitive logical name. The platform derives its physical name. |

## name

string, matches `^[A-Za-z0-9]`, excludes pattern `[^A-Za-z0-9._-]`

## resource

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `uses` | yes | [name](#name) | Label of a platform resource offering granted to this project. |
| `environment` | yes | [name](#name) | Environment label granted for the selected offering on this enrollment. |
| `origin` | no | object | Optional typed traversal resource.<label>.origin referencing a directly entitled private bucket in the same project and environment. |
| `origin.resource` | yes | [name](#name) |  |
| `origin.capability` | yes | `"origin"` |  |
| `keep_images` | no | integer, minimum `1` | Image repositories only. Keep this many of the newest images and expire the rest. Omission keeps every image. |

## operation

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `inputs` | no | map from [name](#name) to string, min length `1` or list of string, min length `1`, distinct items | Values delegated by the pipeline bound to this named operation by the application owner. May be omitted when the pipeline requires no inputs. |

## deployment

Use this form for a site or workspace. [operation](#operation)

Choose this form for `pipeline`, `stage`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `pipeline` | yes | [name](#name) | Name of the pipeline the owner bound to this deployment. The platform checks it, and it selects nothing. |
| `build` | no | [service_build](#service_build) | What the platform's release workflow builds and checks. Written when the template has it. |
| `stage` | yes | list of [service_stage](#service_stage), min items `1` | Labeled blocks in the template's order. |

## service_build

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `dockerfile` | yes | [path](#path) | The Dockerfile. The image is built from its own directory. |
| `check` | yes | `"image"` | Run the command the image names in its label before the image is published. |

## service_stage

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `name` | yes | [name](#name) | The block's label: a logical workload environment name. |
| `approval` | no | [name](#name) | Before the deploy: the approver who must sign this release for this stage. |
| `check` | no | `"image"` | After the deploy: run the image's command in the deployed container. |
| `healthy_for` | no | [duration](#duration) | Last: how long the new container must keep running without a restart. |

## path

A file inside the repository, such as `build/Dockerfile`. Letters, digits, `.`, `_`, `-` and `/`, with no `.` or `..` as a part.

## duration

A whole number of one to six digits that does not start with 0, then `s`, `m` or `h`, such as `5m`.
