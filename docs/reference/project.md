# Project field reference

Contract 0.4.0. Generated from the [project schema](../../schema/project.schema.json).

Named HCL blocks appear as maps keyed by their label. Required fields apply within their containing object. The platform and project guides explain the checks that span declarations.

## Top-level fields

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `contract_version` | yes | `"0.4.0"` | Version of the shared platform and project interface. |
| `project` | yes | [name](#name) | Project ID assigned in platform onboarding. |
| `deployment` | no | map from [name](#name) to [operation](#operation) | Named operation that updates an enrolled target. |
| `job` | no | map from [name](#name) to [operation](#operation) | Named operation that runs bounded work. |

## name

string, matches `^[A-Za-z0-9]`, excludes pattern `[^A-Za-z0-9._-]`

## operation

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `uses` | yes | [name](#name) | Label of a pipeline granted to the project. |
| `inputs` | no | map from [name](#name) to string, min length `1` or list of string, min length `1`, distinct items | Settings delegated by the selected pipeline. |
