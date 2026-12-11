# Contributing

The platform and project interfaces ship together. Update the relevant schema, examples and conformance checks in the same pull request. Coding agents should read [AGENTS.md](AGENTS.md).

## Local development setup

For local development, install Go 1.25 or newer, Python 3.11 or newer, Node.js 24, [pre-commit](https://pre-commit.com) and the GitHub CLI (`gh`).

```sh
git clone https://github.com/Jaws-Platform/contract.git
cd contract
npm ci                                         # commitlint
pre-commit install --hook-type commit-msg      # local commit-msg hook
```

The `commit-msg` hook runs commitlint locally. It is a convenience only; **CI is the authoritative check**.

Run the CI checks locally before opening a pull request:

```sh
npm test
go vet ./...
go test ./...
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests/contract -v
python3 scripts/generate-docs.py --check
```

## Contract documentation

Edit the JSON schemas to change field definitions. Edit the example HCL files to change the snippets shown in the platform and project guides. Run `python3 scripts/generate-docs.py` and commit the resulting Markdown with the source change. CI runs `python3 scripts/generate-docs.py --check` to catch stale pages.

## Commits

Each commit message is a **single-line** Conventional Commit with a type and a scope:

```
type(scope): subject
```

- At most 100 characters, with an imperative, lowercase subject and no trailing period.
- Breaking changes are marked with `!`, for example `feat(schema)!: require a site binding`.
- The **only** content allowed after the header is a blank line followed by `Co-authored-by: Name <email>` trailers (any letter case). No body text; details belong in the pull request description.

commitlint enforces this: `@commitlint/config-conventional` plus the local rules `single-scope`, `subject-lowercase` (which lets Dependabot's fixed `chore(deps): Bump ...` through) and `only-coauthor-trailers` in `tools/commitlint/`. The fixtures in `tests/commitlint/` show accepted and rejected messages; CI checks them.

### Types

`feat`, `fix`, `perf`, `revert`, `docs`, `refactor`, `test`, `build`, `ci`, `style`, `chore`. The set is the same in every repository; see [repository-conventions.md](https://github.com/JWall-Engineering/repository-template/blob/v0.5.0/repository-conventions.md#types) for what each is for.

### Scopes

Every commit names exactly one of this repository's scopes. They are `SCOPES` in `commitlint.config.mjs`; this table mirrors it, in the same order, and `npm test` fails if they drift.

| Scope | Covers |
| --- | --- |
| `schema` | The normalized platform and project schemas |
| `examples` | Public HCL examples and their conformance tests |
| `workflows` | CI workflows and Dependabot configuration |
| `repo` | Repository documentation, contribution rules and tooling |
| `deps` | Dependency updates |
| `release` | Release Please configuration and release pull requests |

## Pull requests

- After the initial scaffold commit, **every change reaches `main` through a pull request**. Direct pushes are blocked.
- Merges are **squash or rebase only**. No merge commits; history is linear.
- The **title must be a valid commit header**, scope included, because a squash merge uses it as the commit message.
- Complete the top-level sections in order, including **Public interface** between **Changes** and **Verification**. [Pull request template](.github/pull_request_template.md)

In **Before** and **After**, compare one concrete use case on the base branch and the proposed branch. Show the smallest relevant HCL or Go example and its observable result for each affected platform author, project author or Go consumer. For a new capability, describe what the earlier version allowed. For a removal, show the outcome for the old input and any replacement. A change to a default, grant or validation rule needs a comparison even when the consumer writes identical code.

In **Consumer impact**, explain the benefit, any regressions or trade-offs, and whether existing consumers need a migration or version-field update. Link the relevant conformance examples or tests. When the public interface is unchanged, replace the three subsections with the exact sentence `No public interface change.` followed by a brief reason that a reviewer can verify against the diff.

GitHub requires these checks on `main`.

| Job | Checks |
| --- | --- |
| `commitlint` | Every commit in the range `base..head`, so rebase-merged commits are all checked |
| `pr-title` | Lints the title as a commit header and checks that author-written PR bodies contain a completed Public interface section. Dependabot and Release Please PRs use their generated bodies. |
| `commitlint-rules` | Unit tests for the local rules, the scopes table, the fixture messages, and the check that every action is pinned to a commit SHA |
| `contract-examples` | Validate the schemas, public examples, rejection fixture and generated Markdown. Vet and test the Go packages that embed the schemas and examples. |

Editing a PR title or body reruns `pr-title` in `pr-title.yml`. Reviewers verify the comparison and the compatibility claim against the diff and linked evidence.

## Issues

Open issues from the forms: **Bug**, **Feature** or **Task**. Blank issues are off.

## Releases and versioning

Releases are managed by [Release Please](https://github.com/googleapis/release-please).

- One version for the whole repository (`release-type: simple`), tagged `vX.Y.Z`, with `v0.3.0` as the first planned public release. Release Please owns `CHANGELOG.md` and `version.txt`; nobody edits them by hand.
- On every push to `main`, the `release-please` workflow opens or updates a release pull request titled `chore(release): release X.Y.Z`, authored by the release bot so CI runs on it. Its credentials, `RELEASE_BOT_CLIENT_ID` and `RELEASE_BOT_PRIVATE_KEY` for the organization's release App `jaws-platform-release-bot`, are secrets of the repository's `release` environment, which deploys from `main` only.
- **Merging the Release Please pull request is the deliberate, human-reviewed act that releases a version.** Nobody creates tags by hand.

| Change | Commit type | Bump |
| --- | --- | --- |
| An incompatible change to a public field or behavior | `feat!` / `fix!` | major (minor while `0.x`) |
| A new contract capability | `feat` | minor |
| A correction | `fix` | patch |
| `docs`, `chore`, `ci`, `refactor`, `test`, `style`, `build` | | no release on their own |

## Repository settings

`scripts/apply-repo-settings.sh Jaws-Platform/contract` applies the settings through the GitHub API:

- Squash and rebase merges only; squash commits use the pull request title and a blank body. Head branches are deleted after merge.
- The `bug`, `enhancement` and `task` labels the issue forms apply.
- A ruleset on `main` requires a pull request, squash or rebase merges, every CI job as a status check and linear history, and blocks force pushes and deletion, with no bypass actors.
