# Service pipelines

This package decides three things for Core, Beacon and the Worker, so that they cannot disagree.

| Question | Functions |
| --- | --- |
| Does a project's pipeline fit the owner's template? | `DecodeTemplate`, `Template.Problems`, `DecodeProject`, `Fit` |
| Which pipeline does this release run? | `Resolve`, `Digest` |
| What did a person approve? | `Sign`, `Verify`, `ParsePublicKey` |

Inputs are normalized JSON: `build` is an object, and `stage` is a list in written order with each block's label as `name`. Pass `DecodeTemplate` only `build` and `stage`: a normalized pipeline block also has `workload`, which it refuses. Pass `DecodeProject` the whole deployment. [Platform guide](../docs/platform.md#define-a-service-pipeline) · [Project guide](../docs/project.md#write-out-a-service-pipeline)

`Verify` proves who signed and what. The caller still compares the approval with the release, the host and the clock. `RestoreAttempt` and `RestoreOf` name the attempts that undo a deploy.

Every reader runs the [shared cases](../examples/pipelines/cases.json). Each case holds a bound pipeline name, a template, a project, and either the exact problems or the digest of the resolved pipeline. Digests use the project `catalog-api` and the deployment `release`.
