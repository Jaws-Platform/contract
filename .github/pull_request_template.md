<!--
Title: one Conventional Commit header with one of this repository's scopes,
for example `feat(schema): add a pipeline workload`. It becomes the squash commit
on main, so write the line you want to read in `git log`.

Complete Public interface on every PR. Use "n/a" for other sections when inapplicable.
-->

## Summary

<!-- What this pull request does, in one or two sentences. -->

## Why

<!-- The problem or the motivation. For a fix: the bug, its root cause, and how to reproduce it. -->

Closes #

## Changes

-

## Public interface

<!-- Compare the same use case for each affected platform author, project author or Go consumer.
If the public interface is unchanged, replace the three subsections below with the exact sentence
"No public interface change." followed by a brief reason reviewers can verify. -->

### Before

<!-- Show the smallest relevant HCL declaration or Go call and its observable result on the base branch.
For a new capability, explain what the consumer could do previously or which input was rejected. -->

### After

<!-- Show the proposed declaration or call and its result. If the syntax stays the same, show how its
behavior changes. For a removal, show what happens to the old input and any supported replacement. -->

### Consumer impact

<!-- Explain what improves, any regressions or trade-offs, and the effect on existing consumers.
Include required migration steps or version updates. Link the conformance cases that verify the comparison. -->

## Verification

<!-- The commands you ran and what they showed, screenshots, or "CI only". -->

## Checklist

- [ ] The title is a Conventional Commit with one of this repository's scopes
- [ ] Every commit is one line, with only `Co-authored-by` trailers after it
- [ ] A breaking change is marked with `!` and explained under Why
- [ ] The Public interface section accounts for the observable effect on consumers
- [ ] Docs are updated where behavior changed
