# Platform field reference

Contract 0.22.0. Generated from the [platform schema](../../schema/platform.schema.json).

Named HCL blocks appear as maps keyed by their label, except `stage` blocks, which are a list in written order with each label as `name`. Required fields apply within their containing object. The platform and project guides explain the checks that span declarations.

## Top-level fields

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `contract_version` | yes | `"0.22.0"` | Version of the shared platform and project interface. |
| `tooling_account` | no | [name](#name) | Registered account alias for shared platform tooling. |
| `registries` | no | list of one of `accounts`, `organizations`, `identities`, `contacts`, `pipelines`, `profiles`, `sites`, `applications`, `environments`, `infrastructure`, distinct items | Each name loads the matching registries/<name>.hcl file from the platform checkout. |
| `account` | no | map from [name](#name) to object |  |
| `account.<label>.display_name` | no | [display_name](#display_name) |  |
| `account.<label>.description` | no | [description](#description) |  |
| `account.<label>.homepage` | no | [homepage](#homepage) |  |
| `account.<label>.icon` | no | [icon](#icon) |  |
| `account.<label>.tags` | no | [tags](#tags) |  |
| `account.<label>.aws_account_id` | yes | string, max length `12`, matches `^[0-9]{12}$` | Twelve-digit identifier of an existing AWS account. |
| `account.<label>.environment` | yes | [name](#name) | Exactly one environment reference for every account, including administrative and inactive accounts. |
| `account.<label>.access` | no | [access](#access) | Additional workforce grants on this registered member account alone. |
| `account.<label>.primary_contact` | no | [name](#name) or [primary_contact](#primary_contact) | Complete primary override, by registry label or inline record. |
| `account.<label>.contacts` | no | one of `inherit`, `unmanaged` or [alternate_overrides](#alternate_overrides) | Alternate overrides by role. Omission and inherit select defaults for verified members. Set inherit to opt the management account into organization defaults. Set unmanaged to preserve all four live records. |
| `account.<label>.unmanaged_contacts` | no | list of one of `primary`, `billing`, `security`, `operations`, distinct items | Roles whose live AWS record should be preserved and whose JAWS ownership should be released if held. |
| `application` | yes | map from [name](#name) to [application](#application) | Applications and their enrolled projects. |
| `organization` | no | map from [name](#name) to [organization_scope](#organization_scope) | One locally named, verified AWS organization. Grants here cover all its active, registered member accounts. |
| `primary_contact` | no | map from [name](#name) to [primary_contact](#primary_contact) | Reusable primary records declared as named blocks in contacts.hcl. |
| `alternate_contact` | no | map from [name](#name) to [alternate_contact](#alternate_contact) | Reusable alternate records declared as named blocks in contacts.hcl. |
| `approver` | no | map from [name](#name) to [approver](#approver) | People who can approve a service stage, by the name a template uses. |
| `managed_group` | no | map from [name](#name) to [managed_group](#managed_group) | Optional groups whose direct membership the platform owner manages in the native IAM Identity Center directory. Other groups can be referenced directly in access blocks. |
| `profile` | no | map from [name](#name) to [profile](#profile) |  |
| `pipeline` | no | map from [name](#name) to [pipeline](#pipeline) |  |
| `infrastructure` | no | map from [name](#name) to [infrastructure](#infrastructure) | Platform offerings keyed by the label a project selects in its resource declaration. |
| `environment` | yes | map from [name](#name) to [environment](#environment) |  |
| `site` | no | map from [name](#name) to [site](#site) |  |

## environment

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | no | [display_name](#display_name) |  |
| `description` | no | [description](#description) |  |
| `kind` | no | one of `workload`, `tooling`, `management` | Only workload environments can host applications. |

## name

string, matches `^[A-Za-z0-9]`, excludes pattern `[^A-Za-z0-9._-]`

## exact_access_name

Exact directory name or OU path segment. Interior spaces are allowed. Leading or trailing whitespace, control characters and wildcard characters are invalid.

## display_name

Human-readable label for presentation. The block label remains the identifier.

## description

Short description for catalogs and previews.

## homepage

HTTPS link for display.

## icon

Icon reference for display. Consumers treat it as inert text.

## tags

String labels for catalog search and grouping. These have no effect on infrastructure tags.

## application

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | no | [display_name](#display_name) |  |
| `description` | no | [description](#description) |  |
| `homepage` | no | [homepage](#homepage) |  |
| `icon` | no | [icon](#icon) |  |
| `tags` | no | [tags](#tags) |  |
| `region` | no | string, matches `^[a-z]{2}(-[a-z0-9]+)+-[0-9]+$`, excludes pattern `[^a-z0-9-]` | AWS region for new regional workloads in every application environment. |
| `environments` | no | list of [name](#name), distinct items | Ordered account references defining active placements and promotion order. |
| `placement` | no | one of `application`, `operator` | Operator placement uses protected bindings and excludes regional settings. |
| `supported_environments` | no | list of [name](#name), min items `1`, distinct items | Supported workload environment references, including inactive names. |
| `projects` | yes | map from [name](#name) to [project](#project) | Projects keyed by globally unique ID. |

## organization_scope

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | no | [display_name](#display_name) |  |
| `description` | no | [description](#description) |  |
| `homepage` | no | [homepage](#homepage) |  |
| `icon` | no | [icon](#icon) |  |
| `tags` | no | [tags](#tags) |  |
| `applications` | no | list of [name](#name), distinct items | Place the union of these applications' environment accounts directly under this scope, together with any explicit accounts. |
| `accounts` | no | list of [name](#name), distinct items | Registered aliases expected immediately below this node. Each physical account has at most one declared placement. Core verifies placement against AWS. |
| `access` | no | [access](#access) | Permission sets inherited by eligible accounts in this scope and its descendants. |
| `primary_contact` | no | [name](#name) | Default primary record by label in contacts.hcl. |
| `contacts` | no | [alternate_defaults](#alternate_defaults) | Default alternate records by role and label in contacts.hcl. |
| `ou` | no | map from [exact_access_name](#exact_access_name) to [organization_scope](#organization_scope) | Child OUs keyed by exact AWS name under this parent. |

## alternate_defaults

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `billing` | no | [name](#name) | Billing default by registry label. |
| `security` | no | [name](#name) | Security default by registry label. |
| `operations` | no | [name](#name) | Operations default by registry label. |

## alternate_overrides

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `billing` | no | [name](#name) or [alternate_contact](#alternate_contact) | Complete billing override by registry label or inline record. |
| `security` | no | [name](#name) or [alternate_contact](#alternate_contact) | Complete security override by registry label or inline record. |
| `operations` | no | [name](#name) or [alternate_contact](#alternate_contact) | Complete operations override by registry label or inline record. |

## primary_contact

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `full_name` | yes | string, min length `1`, max length `50` | Full name. |
| `phone` | yes | string, min length `1`, max length `20`, matches `^[+][0-9 ()-]+$` | International phone number, starting with a plus sign. |
| `company_name` | no | string, min length `1`, max length `50` | Company name, if any. |
| `website_url` | no | string, min length `1`, max length `256` | Website URL, if any. |
| `address` | yes | [contact_address](#contact_address) | Complete mailing address. |

## contact_address

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `line1` | yes | string, min length `1`, max length `60` | First address line. |
| `line2` | no | string, min length `1`, max length `60` | Second address line, if any. |
| `line3` | no | string, min length `1`, max length `60` | Third address line, if any. |
| `city` | yes | string, min length `1`, max length `50` | City. |
| `postal_code` | yes | string, min length `1`, max length `20` | Postal code. |
| `country_code` | yes | string, max length `2`, matches `^[A-Z]{2}$` | Uppercase ISO 3166-1 alpha-2 country code. |
| `state_or_region` | no | string, min length `1`, max length `50` | State or region. Required for US, CA, GB, DE, JP, IN and BR. |
| `district_or_county` | no | string, min length `1`, max length `50` | District or county, if any. |

## alternate_contact

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `name` | yes | string, min length `1`, max length `64` | Contact name. |
| `title` | yes | string, min length `1`, max length `50` | Contact title. |
| `email` | yes | string, min length `1`, max length `254`, matches `^[A-Za-z0-9_+=.#\|!&-]+@[A-Za-z0-9_.-]+[.][A-Za-z0-9_]+$` | Contact email address. |
| `phone` | yes | string, min length `1`, max length `25`, matches `^[0-9 ()+-]+$` | Contact phone number. |

## access

Nest an administrator or read_only block once per permission set in each scope. Supply groups, users, or both. Direct and inherited grants add together.

## access_grantees

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `groups` | no | list of [exact_access_name](#exact_access_name), min items `1`, distinct items | Exact IAM Identity Center group display names, including groups declared in identities.hcl. |
| `users` | no | list of [exact_access_name](#exact_access_name), min items `1`, distinct items | Exact IAM Identity Center usernames for direct grants. |

## managed_group

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | yes | [exact_access_name](#exact_access_name) | Unique directory display name used in access blocks. Creating or adopting a native group requires owner review. |
| `members` | yes | list of [exact_access_name](#exact_access_name), distinct items | Desired direct members by exact existing username. An explicit empty list proposes removing every member of this owned group. |

## repository_url

Use a full HTTPS URL with a host and one or more repository path segments. Nested groups, a custom port (1–65535), percent-encoded spaces and a literal .git suffix are supported. Omit credentials, query strings, fragments, empty or dot segments, and encoded path separators. Match the enrolled spelling exactly.

## profile

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | no | [display_name](#display_name) |  |
| `description` | no | [description](#description) |  |
| `homepage` | no | [homepage](#homepage) |  |
| `icon` | no | [icon](#icon) |  |
| `tags` | no | [tags](#tags) |  |
| `instance_type` | yes | string, min length `1` | Instance type selected by the platform owner. |
| `market` | yes | one of `spot`, `on-demand` | Purchase option used for compute. |
| `max_hours` | yes | integer, minimum `1` | Runtime limit in hours. For training it covers the entire campaign. |
| `max_gpu_seconds` | no | integer, minimum `1` | Cumulative GPU-seconds across all attempts, including failed attempts. |
| `max_retries` | no | integer, minimum `0` | Spot replacement ceiling. Zero permits only the initial attempt. |
| `recovery` | no | one of `review`, `automatic-on-capacity-loss` | Action after verified capacity loss with a compatible checkpoint. |
| `whole_cores` | no | boolean | Request whole CPU cores for the workload. |

## gpu_approvers

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `users` | no | list of [exact_access_name](#exact_access_name), distinct items |  |
| `groups` | no | list of [exact_access_name](#exact_access_name), distinct items |  |

## site

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | no | [display_name](#display_name) |  |
| `description` | no | [description](#description) |  |
| `homepage` | no | [homepage](#homepage) |  |
| `icon` | no | [icon](#icon) |  |
| `tags` | no | [tags](#tags) |  |
| `url` | yes | string, format `uri`, matches `^https://[^\s/?#@]+(?:/[^\s?#]*)?$`, excludes pattern `\s` | The usual HTTPS site address displayed in the local preview. |
| `hosting` | no | object | Optional owner binding to a managed public hosting request. The URL must be the HTTPS root of the chosen hostname. |
| `hosting.resource` | yes | [name](#name) | Exact logical resource label permitted to provision this site. |
| `hosting.environment` | yes | [name](#name) | Enrolled environment that hosts the site and origin. |
| `hosting.hosted_zone_id` | yes | string, matches `^Z[A-Z0-9]+$` | Approved public Route 53 hosted zone containing this hostname. |
| `hosting.error_page` | no | string, matches `^[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*[.]html$` | Optional relative page to serve with HTTP 404 for a missing path. |
| `owned_files` | no | list of string, matches `^[^/]+(?:/[^/]+)*$`, excludes pattern `[\\\u0000-\u001f\u007f]\|(?:^\|/)\.{1,2}(?:/\|$)`, distinct items | Exact keys this publisher may add, overwrite or propose to remove. An explicit empty list on its own grants no keys. Other keys follow any configured owned_paths. |
| `owned_paths` | no | list of string, matches `^[^/]+(?:/[^/]+)*$`, excludes pattern `[\\\u0000-\u001f\u007f?\[\]]\|(?:^\|/)\.{1,2}(?:/\|$)\|(?:^\|/)(?:[^/]+\*\*[^/]*\|\*\*[^/]+)(?:/\|$)`, min items `1`, distinct items | Exact relative paths and wildcard patterns within the publish directory. A single * stays within one segment and ** matches zero or more segments. Omitting both owned_paths and owned_files gives the publisher its entire bound publish directory, subject to the ownership record. |
| `immutable_paths` | no | list of string, min length `1`, distinct items | Cache-policy patterns for site assets. The ownership fields control file ownership. |
| `audience` | no | list of string, min length `1`, min items `1`, distinct items | Identities or groups permitted to access a private site. |
| `mounts` | no | map from [name](#name) to object | Named document sources available to the site. |
| `mounts.<label>.source` | yes | string, min length `1` | Identifier of the mounted document source. |
| `mounts.<label>.read_prefixes` | yes | list of string, min length `1`, distinct items | Prefixes the site may read from this source. |

## infrastructure

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | no | [display_name](#display_name) |  |
| `description` | no | [description](#description) |  |
| `homepage` | no | [homepage](#homepage) |  |
| `icon` | no | [icon](#icon) |  |
| `tags` | no | [tags](#tags) |  |
| `kind` | yes | one of `s3-bucket`, `static-site`, `image-repository` | Built-in resource kind used for grants and shared quota accounting. |
| `origin` | no | object | Default private bucket offering for this site. A caller may select another explicitly authorized origin. |
| `origin.uses` | yes | [name](#name) |  |
| `visibility` | no | one of `private`, `public` | A bucket must remain private. An image repository is private to its account or public for anonymous pulls, and the choice is permanent. |
| `versioning` | no | `true` | Object versioning is enabled, including when the field is omitted. |
| `on_removal` | yes | `"retain"` | Removing the declaration retains the infrastructure, object versions and occupied slots. |

## image_repository_grant

Direct grant to create image repositories. A repository depends on no other offering.

## static_site_grant

Direct hosting grant. The paired S3 grant carries dependency permissions.

## infrastructure_grant

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `infrastructure` | no | list of [name](#name), min items `1`, distinct items | Offering labels that must resolve to the kind named by the grant. |
| `dependencies` | no | map from [name](#name) to list of [name](#name), min items `1`, distinct items | S3 dependencies approved for each static-site offering. This authorizes use as an origin. A separately declared bucket also requires its own direct grant. |
| `environments` | yes | list of [name](#name), min items `1`, distinct items | Environment labels on this enrollment that map to registered accounts. |
| `max_per_project` | yes | integer, minimum `0` | One ceiling for this project and kind across all offerings and environments. Each in-flight, ready or retained bucket occupies one slot. Zero pauses creation. |
| `allowed_names` | no | list of [name](#name), min items `1`, distinct items | Exact, case-sensitive logical resource labels. Omission delegates the choice of any valid label. Listing a name reserves no capacity. |
| `approval_required_in` | no | list of [name](#name), distinct items | Granted environments that require protected approval of the reviewed plan before reserving capacity or making changes. Omission requires no additional approval. |

## project

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | no | [display_name](#display_name) |  |
| `description` | no | [description](#description) |  |
| `homepage` | no | [homepage](#homepage) |  |
| `icon` | no | [icon](#icon) |  |
| `tags` | no | [tags](#tags) |  |
| `repository` | yes | [repository_url](#repository_url) | Full HTTPS repository URL, including the host and complete repository path. JAWS matches this value exactly. The platform verifies the submitting identity separately. |
| `name_prefix` | no | string, matches `^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$`, excludes pattern `[^a-z0-9-]` | Optional prefix for new physical names the platform selects for this project across environments and resource kinds. Omit to use the base name alone. When set, join the prefix and base with a hyphen and validate the complete name for its resource kind. Existing and in-flight bindings keep their recorded names. |
| `max_concurrent_gpu_jobs` | no | integer, minimum `1` | Shared slots across all training and GPU qualification profiles. |
| `gpu_approval_window` | no | string, matches `^[1-9][0-9]*[smh]$`, excludes pattern `[^0-9smh]` | Time from explicit approval to admission, in seconds, minutes or hours. |
| `training_approvers` | no | [gpu_approvers](#gpu_approvers) | People who may approve a single GPU qualification or training plan. |
| `manual_recovery_approvers` | no | [gpu_approvers](#gpu_approvers) | People who may approve one On-Demand continuation. |
| `jobs` | no | map from [name](#name) to object | Named jobs this repository may request. The owner selects the pipeline for each operation. |
| `jobs.<label>.pipeline` | yes | [name](#name) | Platform pipeline for this job. |
| `deployments` | no | map from [name](#name) to object | Named deployments this repository may request. The owner binds each operation to its pipeline and target. |
| `deployments.<label>.pipeline` | yes | [name](#name) | Platform pipeline for this deployment. |
| `deployments.<label>.service` | no | [name](#name) | Logical service target. Required for container-service and forbidden for other workloads. |
| `infrastructure_grants` | no | map from one of `s3-bucket`, `static-site`, `image-repository` to [infrastructure_grant](#infrastructure_grant) | Creation rights keyed by built-in kind. A project without a grant for a kind has no creation rights for that kind. |
| `infrastructure_grants.static-site` | no | [static_site_grant](#static_site_grant) |  |
| `infrastructure_grants.image-repository` | no | [image_repository_grant](#image_repository_grant) |  |
| `site` | no | [name](#name) |  |
| `environments` | yes | list of [name](#name), distinct items | Exact subset of application environment labels available to this project. An empty list selects none. |
| `image_sources` | no | list of [name](#name), distinct items | Image sources permitted for this project. |

## pipeline

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `display_name` | no | [display_name](#display_name) |  |
| `description` | no | [description](#description) |  |
| `homepage` | no | [homepage](#homepage) |  |
| `icon` | no | [icon](#icon) |  |
| `tags` | no | [tags](#tags) |  |
| `workload` | yes | one of `site-publish`, `private-site`, `private-mirror`, `dataset-import`, `run-publication`, `cpu-job`, `cpu-evaluation`, `gpu-training`, `restore-qualification`, `container-service`, `databricks-workspace`, `publish-image` | Built-in behavior selected for the pipeline. |
| `project_inputs` | no | list of [name](#name), distinct items | Input names the project must supply when using this pipeline. |
| `submission_inputs` | no | list of one of `profile`, `image_digest`, `snapshot`, `config`, distinct items | Required inputs selected for one immutable GPU request. |
| `optional_submission_inputs` | no | list of one of `wall_time`, `gpu_time`, `retries`, distinct items | Delegated per-campaign limits. Omission inherits the selected profile ceiling. Only Spot accepts retries. |
| `environment` | no | [name](#name) | Typed workload environment reference in the enrolled application. |
| `checkpoints` | no | string, min length `1` | Dedicated recovery storage, retained indefinitely. |
| `qualification_job` | no | [name](#name) | Enrolled job providing restore evidence for this trainer. |
| `restore_issuer` | no | [name](#name) | Trusted verifier binding for the qualification result. |
| `max_wall_seconds` | no | integer, minimum `1` | Qualification deadline from acceptance, including queues and both phases. |
| `max_gpu_seconds` | no | integer, minimum `1` | Cumulative compute limit over both qualification phases. |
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
| `github_environment` | no | [name](#name) | Protected GitHub environment of the project's registered repository. Only its runs may push images. |
| `profile` | no | [name](#name) |  |
| `build` | no | [service_build](#service_build) | What the platform's release workflow builds and checks. Omit it when the project builds its own image. |
| `stage` | no | list of [service_stage](#service_stage), min items `1` | Labeled blocks in the order a release runs them. Each label is a workload environment, once each, in the application's order and granted to the project. |

### Fields by workload

Every pipeline requires `workload`, and every pipeline except `container-service` requires `project_inputs`. The table lists the extra fields permitted for each workload. The project supplies `project_inputs` in HCL. A GPU request supplies `submission_inputs` at preview and may omit `optional_submission_inputs`. See the [managed GPU requirements](../gpu.md).

| Workload | Other required fields | Other optional fields | Allowed project inputs |
| --- | --- | --- | --- |
| `site-publish` | — | `display_name`, `description`, `homepage`, `icon`, `tags` | exactly `["directory"]` |
| `private-site` | — | `display_name`, `description`, `homepage`, `icon`, `tags` | exactly `["directory"]` |
| `private-mirror` | `allowed_paths`, `writes` | `display_name`, `description`, `homepage`, `icon`, `tags` | `paths` |
| `dataset-import` | `submitters`, `writes`, `verify`, `retention` | `display_name`, `description`, `homepage`, `icon`, `tags` | `manifest` |
| `run-publication` | `submitters`, `writes`, `verify`, `retention` | `display_name`, `description`, `homepage`, `icon`, `tags` | `audit_file` |
| `cpu-job` | `profile`, `writes` | `display_name`, `description`, `homepage`, `icon`, `tags`, `reads` | `entrypoint` |
| `cpu-evaluation` | `profile`, `evaluation` | `display_name`, `description`, `homepage`, `icon`, `tags` | `entrypoint`, `settings`, `openings` |
| `gpu-training` | `allowed_profiles`, `reads`, `writes`, `resume` | `display_name`, `description`, `homepage`, `icon`, `tags`, `submission_inputs`, `optional_submission_inputs`, `environment`, `checkpoints`, `qualification_job` | `entrypoint`, `profile`, `dataset`, `output` |
| `restore-qualification` | `submission_inputs`, `environment`, `profile`, `max_wall_seconds`, `max_gpu_seconds`, `writes`, `restore_issuer` | `display_name`, `description`, `homepage`, `icon`, `tags` | `restore_test`, `fixture` |
| `container-service` | `stage` | `display_name`, `description`, `homepage`, `icon`, `tags`, `build` | — |
| `databricks-workspace` | `reads`, `cost_center` | `display_name`, `description`, `homepage`, `icon`, `tags` | `reads` |
| `publish-image` | `github_environment` | `display_name`, `description`, `homepage`, `icon`, `tags` | exactly `["repository"]` |

## approver

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `public_key` | yes | string, matches `^ed25519:[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]=$` | Ed25519 public key that verifies this person's approvals: `ed25519:` and 32 bytes in base64. The private key stays with the person. |

## service_build

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `dockerfile` | yes | [template_path](#template_path) | Dockerfiles the project may name. The image is built from the Dockerfile's own directory. |
| `check` | yes | `"image"` | Run the command the image names in its label before the image is published. |

## service_stage

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `name` | yes | [name](#name) | The block's label: a logical workload environment name. |
| `approval` | no | [template_approver](#template_approver) | Before the deploy: the approver who must sign this release for this stage. |
| `check` | no | `"image"` | After the deploy: run the image's command in the deployed container. Legal only in the first stage, which is offline. |
| `healthy_for` | no | [template_duration](#template_duration) | Last: how long the new container must keep running without a restart. |

## path

A file inside the repository, such as `build/Dockerfile`. Letters, digits, `.`, `_`, `-` and `/`, with no `.` or `..` as a part.

## duration

A whole number of one to six digits that does not start with 0, then `s`, `m` or `h`, such as `5m`.

## template_path

A literal. The project must write exactly this path. [path](#path)

Choose this form for `any`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `any` | yes | `true` | The project may name any file inside its repository. |

Choose this form for `one_of`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `one_of` | yes | list of [path](#path), min items `1`, distinct items | The project must write one of these. |

## template_approver

A literal. The project must write exactly this approver. [name](#name)

Choose this form for `one_of`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `one_of` | yes | list of [name](#name), min items `1`, distinct items | The project must write one of these. |

## template_duration

A literal. The project must write a duration of this length. [duration](#duration)

Choose this form for `min`, `max`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `min` | yes | [duration](#duration) | Shortest duration the project may write. |
| `max` | yes | [duration](#duration) | Longest duration the project may write. |

Choose this form for `one_of`.

| Field | Required | Value | Description |
| --- | --- | --- | --- |
| `one_of` | yes | list of [duration](#duration), min items `1`, distinct items | The project must write one of these. |
