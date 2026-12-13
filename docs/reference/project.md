# Project field reference

Contract 0.19.0. Generated from the [project schema](../../schema/project.schema.json).

Named HCL blocks appear as maps keyed by their label. Required fields apply within their containing object. The platform and project guides explain the checks that span declarations.

## Top-level fields

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `contract_version` | yes | `"0.19.0"` | Version of the shared platform and project interface. |
| `project` | yes | [name](#name) | Project ID assigned by the application owner. |
| `deployment` | no | map from [name](#name) to [operation](#operation) | Named operation that updates an enrolled target. |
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
