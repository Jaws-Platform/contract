# Start with two repositories

These fictional [owner](owner/.jaws/platform.hcl) and [gateway](gateway/.jaws/project.hcl) templates show the same grant and request as the [image conformance example](../examples/images). They require a Core build supporting Contract 0.22.0. From the Contract checkout, review the pair offline with explicit paths.

```sh
jaws core validate --platform templates/owner/.jaws/platform.hcl \
  --project templates/gateway/.jaws/project.hcl
```

The owner registers the project's exact repository URL and accounts. The project requests two repositories and a publish job. Replace the fictional inputs under separate review before using either template. Copy only the relevant role's **entire** `.jaws` directory into a new repository. Shell globs such as `*` can omit it. Keep the main README at the root and link to the declaration. Keep GitHub workflows in `.github/workflows/`.

## Move an existing declaration

1. In the protected owner checkout move `platform.hcl` and its named `registries/` together under `.jaws/`. Each registry name still resolves to `registries/NAME.hcl` beside the entry.
2. In the project checkout move `project.hcl` or `jaws.hcl` under `.jaws/`, keeping its basename. Use one active declaration per role. Keep V1 YAML and historical fixtures separate.
3. Keep HCL bytes, version, grants and repository or artifact paths unchanged. Check checkout filters, build contexts and explicit CLI paths. Never load owner policy from a project. Send only reviewed files to CI and exclude configuration from published content.
4. Compare normalized owner output (`validate --platform FILE --print`) and project review before and after. Repeat any approval bound to a changed commit, archive or plan. To revert, restore the old paths and callers together.

A service project can also keep `.jaws/pipeline.hcl`, the copy of its template that the owner published. It shows limits and carries no authority, so it does not change the rule above: never load owner policy from a project.

Use explicit paths with existing Core versions. With a reader supporting directory discovery, pass the trusted owner root as `--platform` and the project root as `--project`. Discovery rejects multiple candidates, including old and new paths together. The file layout has no effect on the HCL schema or the Go example paths.
