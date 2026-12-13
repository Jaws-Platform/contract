# GPU jobs in Contract 0.20.0

The [fictional owner](../examples/gpu/platform.hcl) offers [two GPU profiles](../examples/gpu/registries/profiles.hcl) and [two pipelines](../examples/gpu/registries/pipelines.hcl). The [application](../examples/gpu/registries/applications.hcl) enrolls a repository for the named jobs `qualify` and `train`. The [project](../examples/gpu/project.hcl) supplies its own restore test, fixture, trainer entry point and logical data and result locations. These examples use explicit HCL paths. For directory discovery, put each role’s declaration and the owner registries in the respective repository’s `.jaws/` directory.

## Owner choices

- Set a shared `max_concurrent_gpu_jobs` and a positive `gpu_approval_window` per project. The latter limits the time from a human approval to admission. Assign exact users and groups in `training_approvers` for both jobs. Assign `manual_recovery_approvers` separately for On-Demand continuations.
- Choose the qualification profile and issuer. The shared wall and GPU limits must fit that profile. Its scratch storage must be separate from data, checkpoints and final outputs.
- Grant the training profiles and a qualification job in the same enrolled environment. Each managed profile sets `max_hours` for total elapsed time and `max_gpu_seconds` for cumulative compute. On-Demand requires `review`. Spot requires `automatic-on-capacity-loss` and an explicit nonnegative `max_retries`.
- The managed form requires `submission_inputs`, `environment`, `checkpoints`, `qualification_job` and `resume = "last-complete-compatible-checkpoint"`. Older training declarations without managed bindings remain readable. They cannot authorize the managed job.

## One experiment

Select a committed [config](../examples/gpu/experiments/run-42.json), frozen input snapshot, immutable image digest and profile at preview. Use `optional_submission_inputs` to delegate smaller limits. Each omitted value inherits the selected profile ceiling. An explicit Spot retry count of zero disables replacements. On-Demand rejects the retry field even when zero. Neither market permits automatic fallback to the other.

A preview never reserves a GPU. Every qualification job and training campaign needs its own explicit approval. A matching qualification result can be reused, but spending authority cannot. Registry references, selected limits, identity, evidence and approval require checks outside JSON Schema. The declarations alone cannot start a job.
