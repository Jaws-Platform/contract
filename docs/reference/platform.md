# Platform field reference

Contract 0.8.0. Generated from the [platform schema](../../schema/platform.schema.json).

Named HCL blocks appear as maps keyed by their label. Required fields apply within their containing object. The platform and project guides explain the checks that span declarations.

## Top-level fields

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `contract_version` | yes | `"0.8.0"` | Version of the shared platform and project interface. |
| `tooling_account` | no | [name](#name) | Registered account alias for shared platform tooling. |
| `registries` | no | list of one of `accounts`, `access`, `pipelines`, `profiles`, `sites`, `onboarding`, `resource_types`, distinct items | Each name loads the matching registries/<name>.hcl file from the platform checkout. |
| `account` | no | map from [name](#name) to object |  |
| `account.<label>.aws_account_id` | yes | string, max length `12`, matches `^[0-9]{12}$` | Twelve-digit identifier of an existing AWS account. |
| `account_access` | no | map from [name](#name) to [account_access](#account_access) | Optional platform-owner grants for workforce access to registered AWS member accounts through IAM Identity Center. |
| `profile` | no | map from [name](#name) to [profile](#profile) |  |
| `pipeline` | no | map from [name](#name) to [pipeline](#pipeline) |  |
| `resource_type` | no | map from [name](#name) to [resource_type](#resource_type) | Platform offerings keyed by the label a project selects in its resource declaration. |
| `onboarding` | yes | map from [name](#name) to [onboarding](#onboarding) |  |
| `site` | no | map from [name](#name) to [site](#site) |  |

## name

string, matches `^[A-Za-z0-9]`, excludes pattern `[^A-Za-z0-9._-]`

## exact_access_name

Exact directory name or OU path segment. Interior spaces are allowed. Leading or trailing whitespace, control characters and wildcard characters are invalid.

## account_access

Supply exactly one of `group`, `user`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `group` | no | [exact_access_name](#exact_access_name) | Exact display name of one existing IAM Identity Center group. Supply exactly one of group and user. |
| `user` | no | [exact_access_name](#exact_access_name) | Exact user name of one existing IAM Identity Center user. Supply exactly one of group and user. |
| `permission_set` | yes | one of `administrator`, `read_only` | Standard AWS account permission set to assign to the selected principal. |
| `scope` | yes | [access_scope](#access_scope) | Exactly one target selector. Only registered, verified member accounts are eligible. |

## access_scope

Supply exactly one of the listed fields.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `organization` | no | `true` | Select all registered member accounts verified in the platform's AWS organization. |
| `ou` | no | list of [exact_access_name](#exact_access_name), min items `1` | Select registered member accounts verified under this OU, including its descendants. Supply exact OU names in order from the root. |
| `account` | no | [name](#name) | Select one existing account alias from the platform account registry. The authority must verify it is a member account. |

## repository_url

Use a full HTTPS URL with a host and one or more repository path segments. Nested groups, a custom port (1–65535), percent-encoded spaces and a literal .git suffix are supported. Omit credentials, query strings, fragments, empty or dot segments, and encoded path separators. Match the enrolled spelling exactly.

## profile

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `instance_type` | yes | string, min length `1` | Instance type selected by the platform owner. |
| `market` | yes | one of `spot`, `on-demand` | Purchase option used for compute. |
| `max_hours` | yes | integer, minimum `1` | Runtime limit in hours. For training it covers the entire campaign. |
| `whole_cores` | no | boolean | Request whole CPU cores for the workload. |

## site

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `url` | yes | string, format `uri`, matches `^https://[^\s/?#@]+(?:/[^\s?#]*)?$`, excludes pattern `\s` | The usual HTTPS site address displayed in the local preview. |
| `owned_files` | yes | list of string, matches `^[^/]+(?:/[^/]+)*$`, excludes pattern `[\\\u0000-\u001f\u007f]\|(?:^\|/)\.{1,2}(?:/\|$)`, distinct items | Exact keys this publisher may add, overwrite or propose to remove. Missing entries remain protected. |
| `immutable_paths` | no | list of string, min length `1`, distinct items | Cache-policy patterns for site assets. The owned_files list controls file ownership. |
| `audience` | no | list of string, min length `1`, min items `1`, distinct items | Identities or groups permitted to access a private site. |
| `mounts` | no | map from [name](#name) to object | Named document sources available to the site. |
| `mounts.<label>.source` | yes | string, min length `1` | Identifier of the mounted document source. |
| `mounts.<label>.read_prefixes` | yes | list of string, min length `1`, distinct items | Prefixes the site may read from this source. |

## resource_type

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `kind` | yes | `"s3-bucket"` | Built-in resource kind used for grants and shared quota accounting. |
| `visibility` | yes | `"private"` | The bucket must remain private. |
| `versioning` | no | `true` | Object versioning is enabled, including when the field is omitted. |
| `on_removal` | yes | `"retain"` | Removing the declaration retains the managed bucket, its object versions and its occupied slot. |

## resource_grant

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `resource_types` | yes | list of [name](#name), min items `1`, distinct items | Offering labels that must resolve to the kind named by the grant. |
| `environments` | yes | list of [name](#name), min items `1`, distinct items | Environment labels on this enrollment that map to registered accounts. |
| `max_per_project` | yes | integer, minimum `0` | One ceiling for this project and kind across all offerings and environments. Each in-flight, ready or retained bucket occupies one slot. Zero pauses creation. |
| `allowed_names` | no | list of [name](#name), min items `1`, distinct items | Exact, case-sensitive logical resource labels. Omission delegates the choice of any valid label. Listing a name reserves no capacity. |
| `approval_required_in` | no | list of [name](#name), distinct items | Granted environments that require protected approval of the reviewed plan before reserving capacity or making changes. Omission requires no additional approval. |

## onboarding

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `repository` | yes | [repository_url](#repository_url) | Full HTTPS repository URL, including the host and complete repository path. JAWS matches this value exactly. The platform verifies the submitting identity separately. |
| `name_prefix` | no | string, matches `^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$`, excludes pattern `[^a-z0-9-]` | Optional prefix for new physical names the platform selects for this project across environments and resource kinds. Omit to use the base name alone. When set, join the prefix and base with a hyphen and validate the complete name for its resource kind. Existing and in-flight bindings keep their recorded names. |
| `jobs` | no | map from [name](#name) to object | Named jobs this repository may request. The owner selects the pipeline for each operation. |
| `jobs.<label>.pipeline` | yes | [name](#name) | Platform pipeline for this job. |
| `deployments` | no | map from [name](#name) to object | Named deployments this repository may request. The owner binds each operation to its pipeline and target. |
| `deployments.<label>.pipeline` | yes | [name](#name) | Platform pipeline for this deployment. |
| `deployments.<label>.service` | no | [name](#name) | Logical service target. Required for container-service and forbidden for other workloads. |
| `resource_grants` | no | map from `"s3-bucket"` to [resource_grant](#resource_grant) | Creation rights keyed by built-in kind. A project without a grant for a kind has no creation rights for that kind. |
| `site` | no | [name](#name) |  |
| `environments` | no | map from [name](#name) to [name](#name) | Maps environment labels to registered account aliases. Across all enrollments, including unused bindings, each physical AWS account ID can serve only one environment label. |
| `image_sources` | no | list of [name](#name), distinct items | Image sources permitted for this project. |

## pipeline

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `workload` | yes | one of `site-publish`, `private-site`, `private-mirror`, `dataset-import`, `run-publication`, `cpu-job`, `cpu-evaluation`, `gpu-training`, `container-service`, `databricks-workspace` | Built-in behavior selected for the pipeline. |
| `project_inputs` | yes | list of [name](#name), distinct items | Input names the project must supply when using this pipeline. |
| `allowed_paths` | no | list of string, min length `1`, distinct items | Source paths permitted by a mirror pipeline. |
| `writes` | no | list of string, min length `1`, distinct items | Output locations the pipeline may write. |
| `reads` | no | list of string, min length `1`, distinct items | Data locations the pipeline may read. |
| `submitters` | no | list of string, min length `1`, distinct items | Identities permitted to submit the operation. |
| `allowed_profiles` | no | list of string, min length `1`, distinct items | Compute profiles available for project selection. |
| `verify` | no | string, min length `1` | Verification policy for imported or published data. |
| `retention` | no | string, min length `1` | Retention policy for data produced by the pipeline. |
| `evaluation` | no | string, min length `1` | Type of evaluation performed by the job. |
| `resume` | no | string, min length `1` | Checkpoint recovery policy for a training campaign. |
| `cost_center` | no | string, min length `1` | Cost attribution label for the workload. |
| `profile` | no | [name](#name) |  |
| `stages` | no | list of [stage](#stage), min items `1` | Complete container release route and its gates in deployment order. Use dev or prod alone, dev/prod, stage/prod, or dev/stage/prod. Each target must bind to its own physical account. |

### Fields by workload

Every pipeline requires `workload` and `project_inputs`. The table lists the extra fields permitted for each workload. A delegated input becomes required in a project that uses the pipeline.

| Workload | Other required fields | Other optional fields | Allowed project inputs |
| --- | --- | --- | --- |
| `site-publish` | — | — | exactly `["directory"]` |
| `private-site` | — | — | exactly `["directory"]` |
| `private-mirror` | `allowed_paths`, `writes` | — | `paths` |
| `dataset-import` | `submitters`, `writes`, `verify`, `retention` | — | `manifest` |
| `run-publication` | `submitters`, `writes`, `verify`, `retention` | — | `audit_file` |
| `cpu-job` | `profile`, `writes` | `reads` | `entrypoint` |
| `cpu-evaluation` | `profile`, `evaluation` | — | `entrypoint`, `settings`, `openings` |
| `gpu-training` | `allowed_profiles`, `reads`, `writes`, `resume` | — | `entrypoint`, `profile`, `dataset`, `output` |
| `container-service` | `stages` | — | `acceptance_test` |
| `databricks-workspace` | `reads`, `cost_center` | — | `reads` |

## gate

Choose this form for `healthy_for`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `healthy_for` | yes | string, matches `^[1-9][0-9]*(s\|m\|h)$` | Required period of observed health. |

Choose this form for `approval`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `approval` | yes | [name](#name) | Approver required to pass the gate. |

Choose this form for `verified_evaluation`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `verified_evaluation` | yes | object |  |
| `verified_evaluation.producer` | yes | string, min length `1` | Project and job that produce evaluation evidence. |
| `verified_evaluation.baseline` | yes | `"current-champion"` | Baseline against which the evaluation must be verified. |
| `verified_evaluation.reuse` | yes | `"exact-match"` | Rule for reusing prior evaluation evidence. |

Choose this form for `test`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `test` | yes | `"project.acceptance_test"` | Project acceptance test to run. |

## stage

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `target` | yes | one of `dev`, `stage`, `prod` | Canonical service stage bound by the project's environments map. |
| `before_deploy` | no | list of [gate](#gate), min items `1` | Ordered gates evaluated before deployment to this target. |
| `after_deploy` | no | list of [gate](#gate), min items `1` | Ordered gates evaluated after deployment to this target. |
