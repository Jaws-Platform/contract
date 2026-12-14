# Image checks

A service team knows one thing the platform cannot: how to tell that its own service works. A container image names that test as one command in a label. The platform runs the command inside the image, reads its exit code and writes the record. The repository needs no script that drives containers or validates deployment receipts.

This page is the specification. A release workflow, a host adapter or another CI system can implement it. `check = "image"` in a [service pipeline](platform.md#define-a-service-pipeline) asks for it, at build and in the first stage.

## Name the check

```dockerfile
LABEL io.github.jaws-platform.check.v1='["/app/check","--offline"]'
```

The stored value is JSON of at most 512 bytes: one array of 1 to 16 nonempty strings. After decoding, every character is printable ASCII, U+0020 through U+007E. Anything else is malformed, including an empty value.

The array is an exec-form command. The platform adds no shell, though a project may name one. Every reader must accept and reject the same values, so a reader tests itself against the [label vectors](../examples/image-check/labels.json).

The label is part of the image digest, so nobody can change the command after the image is admitted. A label inherited from a base image counts. Pin that base by digest if you rely on it. An incompatible change to this specification uses a new label name.

## Where it runs

| | Build check | Stage check |
| --- | --- | --- |
| When | After the build, before publication | After each deploy to the first stage, on retry, and again before that stage's next deploy |
| How | A new container, with the first element as the entrypoint and the rest as arguments | The same command, executed in the deployed container |
| `JAWS_CHECK` | `build` | `stage` |
| Run by | The release workflow | The stage's host |

`JAWS_CHECK` is the only value the platform supplies. A check that needs a fixture, such as an inert token, creates it when `JAWS_CHECK` is `build`.

Both runs have no network. A stage host refuses the check unless the stage is configured offline and the container has no network. The owner keeps live secrets out of that stage. Because the check runs more than once against one container, it must be repeatable.

The build check runs with no image pull, the image's own user, no added capabilities or privileges, a 64 MiB writable `/tmp`, 2 GiB of memory and at most 256 processes. No host path, container socket or host namespace is available. It does not start the service.

## Verdict

- Exit code 0 passes. Any other exit code fails.
- The build check has 45 seconds. A stage host allows at least that long. A timeout fails, and whoever ran the check ends the process it started.
- A missing or malformed label fails. A stage host finds this out before it stops the running version.
- Output never changes the verdict.

At most 6,144 bytes of standard output are read. If they hold exactly one JSON object and the record stays within 7,680 bytes, the object is kept as `details`. Otherwise `details` is null and only its checksum is kept. `details` is project text and may contain anything the container can read, so it never reaches events, logs or messages. The build check may show a bounded tail of standard error to the project's own CI. A stage host never returns standard error.

## Result

A build check writes one file, for a pass or a failure:

```json
{
  "schema": "jaws.check-result/1",
  "context": "build",
  "image_digest": "sha256:5f70bf18a086007016e948b04aed3b82103a36bea41755b6cddfaf10ace3c6ef",
  "label": "io.github.jaws-platform.check.v1",
  "argv_sha256": "sha256:163fa89f3e53cea556330e825e31bd9715e943a39ff9615956158877c2f074a2",
  "outcome": "passed",
  "reason": null,
  "exit_code": 0,
  "duration_ms": 4012,
  "network_mode": "none",
  "details": {},
  "details_sha256": "sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
}
```

| Field | Value |
| --- | --- |
| `outcome` | `passed` or `failed` |
| `reason` | Null on a pass. Otherwise `exit_nonzero`, `timeout`, `missing_label` or `malformed_label` |
| `argv_sha256` | SHA-256 of the stored label value's bytes. Null for a missing label |
| `exit_code` | Null on a timeout or a label problem |
| `duration_ms`, `details_sha256` | Null on a label problem. `details_sha256` covers the standard output bytes that were read |

A stage host reports the image, network mode and `details` in its own report. It adds a `check` object with the remaining fields, `context` set to `stage`, and `command_source`: `label`, or `host_fallback` when the owner listed a command for an image released before it had a label. Under `host_fallback`, `label` is null and `argv_sha256` covers the configured value.

## What a result proves

A build check result is reported by the project's CI. The platform can rely on it only where the publisher role trusts one exact release workflow. The stage check is run by the owner's host, which makes it the first result the platform enforces.

A check that passed at build can still fail on a stage. One is a fresh container with fixtures and the other is the running service.
