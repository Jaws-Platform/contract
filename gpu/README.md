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
