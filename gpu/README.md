# Managed GPU records for offline integration

The Go package adds a versioned operation protocol alongside the 0.20.0 HCL contract. Existing platform and project files, embedded schemas and generated references keep their published shape. The [fictional jobs](../examples/gpu) and [owner guide](../docs/gpu.md) remain the two authoring examples.

## Example

The protected installation resolves a named job and a reviewed Git file. Selection leaves the requested durations unspecified and explicitly disables Spot recovery.

```go
zero := int64(0)
selection := gpu.Selection{
    Job: "train", Profile: "single-spot", Snapshot: "s42",
    Path: "experiments/run-42.json", Raw: committedBytes, Retries: &zero,
}
plan, err := enrollment.Policy.Resolve(selection, signedPass, serverTime)
```

Verify the enrollment under an independently installed Ed25519 public key before using it. For qualification use only the assigned job name and a nil pass. The protected profile pins one numbered definition, image, role, GPU, instance type, runtime, market and one native attempt. Every attached capacity entry must agree. Separate qualification roles and scratch storage prevent candidate access.

A plan captures the image descriptor, SHA-256 of a closed numeric JSON Schema, tested ranges, immutable data manifest, named version inventory, source file bytes and resolved numbers. The schema subset supports required numeric and integer properties with inclusive bounds. Extra fields, external references, duplicate keys, implicit defaults, unsupported types and settings outside coverage fail closed. Repository and policy revisions come from the separately verified enrollment. The quote records UTC seconds, integer micro-USD per host hour, exclusions and a conservative host allowance. Estimates round up.

## Identity and verification

Use the exact Go JSON representation of the typed value when computing Hash. The raw file remains a byte slice. Signed messages prepend the GPU v1 domain and purpose. Set the signature under verification to nil before encoding. The approval signs the project, job, request, plan digest, person and exclusive cutoff. A separate spend issuer signs the decision with its signature and the bounded amount and expiry. Only a human in the current designated list can approve. Recovery uses a separate signed decision tied to version, previous provider ID, checkpoint, configuration, remaining seconds and deadline. A completed qualification supplies a signed change-based pass with distinct hosts, matching next update, negative control and versioned evidence. It grants no spending rights.

The [tests](verify_test.go) cover record parsing, inventory boundaries, two signatures and the inclusive start and exclusive end of the admission window. Use the published module and verified checksum before updating any dependent repository. This candidate contains no signer, test key, provider adapter or dispatch mode.

## Execution evidence

[Decision and recovery payloads](journal.go) derive their scope from a submission or the paused status. The issuer still supplies the human identity, explicit decision, time and signature. Admission binds the original queue position and limit. The [receipt checks](authority.go) separate internal consistency from signature and policy verification.

The launcher stages only the selected experiment, effective parameters, dataset versions, executable identities, restore record, authorized prefixes and timing information. A restore pass binds both provider IDs. A capacity report must identify a matching host and event time, final writer fence and drain. A missing start timestamp requires independent confirmation that the job never started.

The [local journal](local/journal.go) requires a private directory with atomic hard links and durable file and directory sync. Keep it separate from PostgreSQL backups. Identical archive writes can replay. Send and startup permissions require exclusive creation even for identical bytes. The single-host implementation supplies no multi-host consistency or privilege separation.

## Installation cutoff

[Dispatch decisions](dispatch.go) use a separate signature domain under the installation root. The protected journal is private to one installation. A new project starts closed. An affirmative decision binds the project, repository, workload account, region, environment, bucket and job names. It confers no job approval, recovery review or spend grant.

Record a signed negative decision before rollback. The cutoff is monotonic for that project in this journal. Repeated identical decisions are safe. Replaying a previous activation after closure fails. A project change cannot bypass the closure under the same name. Keep the original journal, approvals and job receipts available for reconciliation. There is no reactivation procedure in this candidate.

## Enrollment and reuse checks

Each principal has its own signing key when one is configured. The installation root, spend issuer and restore verifier must all use distinct keys outside that directory. A Worker identity cannot also be human. A single human can still receive multiple explicit permissions. [Enrollment tests](enrollment_test.go) cover unsafe aliases, changes of target and ambiguous numeric inputs.

Restore evidence binds the same project, repository, account, region, environment, job names, bucket and scratch prefix as its qualification, along with the trainer, issuer and test profile. Moving evidence to another target cannot carry a pass. A fresh experiment or price alone leaves the pass valid. The effective experiment numbers must round trip through the decimal representation of a float64 without changing their value. For example, 0.50 and 5e-1 are equivalent, while 128.00000000000001 cannot silently become the integer 128.
