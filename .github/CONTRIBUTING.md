<!--
title: '🤝 CONTRIBUTING GUIDELINES'
description: 'The contribution workflow, commit standard, and pull request process for this repository.'
type: guide
keywords: [pull-requests, conventional-commits, code-quality]
-->

<div align="center">

# 🤝 CONTRIBUTING GUIDELINES

<a name="top"></a>

**Accelerating the engineering ecosystem through structured and safe contributions.**

_Small diffs. Green gates. Shared standards._

</div>

---

> [!IMPORTANT]
> **Read the repository's root `AGENTS.md` first.** It holds the universal rules AI coding agents
> follow here, then this repository's own rules. It is written for agents and worth a person's two
> minutes too. Using AI? The [AI policy](#-ai-assisted-contributions) below says how.

---

## 🎯 Our Philosophy

We value **small, frequent, and high-quality** contributions that adhere to established patterns.
Every change should move the project closer to being more stable, secure, and maintainable. We do
not accept "code dumps". Every line should be justified and tested.

---

## 🏗️ Getting Started

### 1. Prepare Your Environment

- Read the repository's root `AGENTS.md`, then its `README.md`.
- Fork the repository (external contributors) or branch from it (maintainers).
- Install dependencies the way CI does: the commands `.github/workflows/checks.yml` runs as
  `lint-command`, `test-command`, and `build-command` are the authority, and the
  [development container](../.devcontainer/README.md) sets up the repository's part for you.
- Switch on the git hooks, once per clone. They check each commit message and sign-off, and scan
  what you stage for secrets, before git records anything: the same checks a pull request runs.

  ```bash
  git config core.hooksPath .github/scripts/hooks
  ```

> [!TIP]
> **New here?** Start with issues labeled **`good first issue`** or **`help wanted`**: small,
> well-scoped tasks that need no deep context.

### 2. Branching

- **Target branch:** open pull requests against the repository's default branch unless its README
  says otherwise. Production/release branches are promoted to, never committed to directly.
- **Naming convention:** `<type>/<topic>`, where the type is one of the commit types below:
  - `feat/short-description`
  - `fix/issue-description`
  - `docs/what-changed`

---

## 🧱 Development Standards

### Commit Messages

We use **[Conventional Commits](https://www.conventionalcommits.org/)** (`type(scope): summary`).
Where a repository automates releases, this format is what its tooling reads to generate changelogs
and determine version numbers, so treat it as load-bearing rather than cosmetic.

- **Format:** `type(scope): summary`
- **Types:** `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`,
  `revert`, `security`
- **Body:** say why the change was made, not only what it does.
- **Trailers:** any `Co-Authored-By:` lines, then your `Signed-off-by:` as the last line (see
  [AI-Assisted Contributions](#-ai-assisted-contributions) and the
  [DCO sign-off](#1-opening-the-pr) below).

### Code Quality Checklist

- **Linting**: code must pass the linter before submission (the `lint-command` in
  `.github/workflows/checks.yml`).
- **Testing**: logic changes require tests (its `test-command`).
- **Documentation**: update the docs when your change affects behavior or setup.

### Test Policy (required)

This is a **mandated policy**, not a preference:

- **Every change that adds or changes functionality MUST add or update tests** covering the new
  behavior. A pull request that changes logic without touching tests will be asked to add them.
- **Document the tests you add** in the pull request description. Say what behavior each new test
  pins down, so reviewers can confirm coverage matches intent.
- **Bug fixes get a regression test** that fails before the fix and passes after.
- A green suite is part of the zero-failure CI gate below.

### Coding Style

- **Formatting**: the repository's formatter is the authority; run it before pushing.
- **Naming**: follow the convention of the language you are writing in; consistency with the
  surrounding file beats consistency with any other project.
- **Types**: where the language has a strict mode, use it; prefer an explicit type at a public
  boundary over an inferred one.
- **Logic**: throw errors with enough context to act on, and catch them at the boundary; favor pure
  functions and immutability; use guard clauses instead of deep nesting.

### Testing Standards

- **Location**: unit tests go in `tests/unit/`, unless the language keeps them beside the source
  (`foo_test.go`, `foo.test.ts`) or the project's test tool looks elsewhere, such as `spec/`;
  integration and end-to-end suites go in `tests/integration/` and `tests/e2e/`. Where the README or
  `AGENTS.md` describes this project's own layout, follow that.
- **Mocking**: always mock network and API calls; isolate pure logic from heavy dependencies.
- **Structure**: descriptive names and assertions, e.g. `<unit> should <behavior> when <condition>`.
- **Gate**: no filler assertions; every logic change earns a meaningful test.

### Workflow (CI) Authoring

- **Naming**: `kebab-case.yml` files with explicit `on:` triggers.
- **Security**: pin third-party actions to a full commit SHA or a stable tag; declare a top-level
  `permissions: {}` and grant scopes per job; never print secrets.
- **Reliability**: set `timeout-minutes` on every job with `steps:` (GitHub refuses it on a job
  that calls a reusable workflow, which sets its own), use `concurrency` groups, and move logic
  longer than a few lines into a script under `.github/scripts/` rather than inline YAML.

---

## 🤖 AI-Assisted Contributions

This is this repository's AI policy. An AI agent reads it before its first commit or post here; a
person using one should read it too.

**AI-assisted contributions are welcome when a person takes responsibility for them.** The rules
that follow from that:

- **A person owns the change.** Whoever opens the pull request has read what the AI produced,
  stands behind it, and answers for it in review. The AI is a tool that person used, not the
  contributor.
- **The person is the author and signs off.** Every commit is authored with that person's own git
  identity, never an AI's, and ends with that person's `Signed-off-by:`. The sign-off certifies the
  Developer Certificate of Origin, which only a person can do. An agent that finds
  `git config user.email` unset, or set to an AI, asks whose identity to use rather than guessing.
- **The AI is credited as a co-author.** Each commit an AI shaped carries a `Co-Authored-By:`
  trailer naming the model and its vendor's no-reply address, above the sign-off. A commit the
  person wrote alone carries none.
- **The pull request says what the AI did.** Tick the AI assistance box in the pull request
  template and say, in a sentence or two, what the AI wrote, changed, or checked.
- **Agents read `AGENTS.md` before anything else and follow it.** Its rules apply to every agent
  working in the repository, alongside this guide.

A commit an AI helped with ends like this:

```text
Co-Authored-By: <model> <vendor no-reply address>
Signed-off-by: Your Name <you@example.com>
```

---

## 🌿 The Pull Request Process

### 1. Opening the PR

- Target the default branch.
- Keep each pull request to **one goal**, with a commit per task and under 2,000 changed lines
  unless a maintainer agrees to more.
- Complete the [pull request template](pull_request_template.md) in full; pull requests with an
  empty description may be closed.
- **Sign off your commits (DCO).** Adding a `Signed-off-by` line certifies the
  [Developer Certificate of Origin](https://developercertificate.org/), meaning you wrote the
  change or have the right to submit it. Git does it for you:

  ```bash
  git commit -s -m "feat(scope): summary"
  ```

  This appends `Signed-off-by: Your Name <you@example.com>` from your git identity. The
  **✍️ DCO Sign-Off** check fails a pull request whose human-authored commits lack it, and
  contributions are licensed inbound under the repository's [license](../LICENSE).

### 2. CI Gating

- Pull requests run the repository's CI gates: typically linting, tests, build verification, and
  security analysis.
- **Zero-failure policy**: all checks must be green before review begins.

### 3. Review Etiquette

- Expect a maintainer review before merge. Single-maintainer repositories may run without a
  required approval; CI still gates every merge.
- Be responsive to feedback.
- Use clear feedback prefixes: `[BLOCKER]`, `[SUGGESTION]`, `[NIT]`.

---

## ⚙️ Automation vs. Manual

Knowing what a workflow already does for you is what keeps a contribution small. Every row below
names a file in `.github/workflows/`; the logic it calls lives in `tannergolden/standards`.

| Task                       | Handling     | Tooling                                                      |
| :------------------------- | :----------- | :----------------------------------------------------------- |
| **Lint, Test & Build**     | 🤖 Automated | `checks.yml` (required check `ci`)                           |
| **Dependency Review**      | 🤖 Automated | `checks.yml` (required check `ci`; public repositories)      |
| **Secret Scanning**        | 🤖 Automated | `checks.yml` (required check `secrets`)                      |
| **Static Analysis**        | 🤖 Automated | `checks.yml` (CodeQL, advisory)                              |
| **Workflow Linting**       | 🤖 Automated | `checks.yml` (actionlint, zizmor)                            |
| **PR Title Validation**    | 🤖 Automated | `semantic-pr.yml`                                            |
| **DCO Sign-Off Check**     | 🤖 Automated | `semantic-pr.yml` (required check `pr`; bot PRs exempt)      |
| **PR Triage & Labeling**   | 🤖 Automated | `governance.yml`                                             |
| **Stale Issue Cleanup**    | 🤖 Automated | `governance.yml` (weekly)                                    |
| **Slash Commands**         | 🤖 Automated | `governance.yml`                                             |
| **Runner Egress Audit**    | 🤖 Automated | Harden-Runner (first step of every job)                      |
| **Supply-Chain Score**     | 🤖 Automated | `scorecard.yml` (weekly, public repositories)                |
| **Pre-Commit Checks**      | 🤖 Automated | `.github/scripts/hooks/` (commit message, sign-off, secrets) |
| **Code Formatting**        | 🤖 Automated | `auto-format.yml` (opens a PR, never pushes to your branch)  |
| **Dependency Updates**     | 🤖 Automated | Dependabot + `dependabot-automerge.yml` (patch & minor only) |
| **CI Failure Escalation**  | 🤖 Automated | `ci-failure-alert.yml`                                       |
| **Stub Ceiling Checks**    | 🤖 Automated | `verify-stubs.yml` (on each workflow change, and weekly)     |
| **Branch Protection**      | 🤖 Automated | Rulesets, applied by dispatching `apply-standards.yml`       |
| **Merge Gate (green CI)**  | 🤖 Automated | Required status checks, set by those rulesets                |
| **Priority Assessment**    | 🧑‍💻 Manual    | Human Review                                                 |
| **Architectural Sign-off** | 🧑‍💻 Manual    | Code Review Approval                                         |
| **Merging to Production**  | 🧑‍💻 Manual    | Human Promotion                                              |

---

## 🔗 See also

- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security Policy](SECURITY.md)
- [Support](SUPPORT.md)
- [Governance](GOVERNANCE.md)
- [Universal rules for AI coding agents](https://github.com/tannergolden/intelligence), which
  this repository's `AGENTS.md` carries
- [Engineering standards](https://github.com/tannergolden/standards/blob/HEAD/docs/README.md)

---

<div align="center">

**Structured contributions. Predictable growth.**

[↑ Back to Top](#top)

<br />

Built with ❤️ by [@tannergolden](https://github.com/tannergolden).

</div>
