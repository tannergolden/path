<!--
title: '📒 CHANGELOG'
description: 'What changed in each release of this template, newest first, so an owner can see what a Template Sync will bring before running it.'
type: record
-->

<div align="center">

# 📒 CHANGELOG

<a name="top"></a>

**Every release of the template, and what it changed.**

_Read it before you sync._

</div>

---

Each release of this template is what 🔄 Template Sync offers a generated
repository, so this is the place to read what a sync will bring before running
it. The format follows [Keep a Changelog](https://keepachangelog.com/), and the
versions follow [Semantic Versioning](https://semver.org/): a new major is one
no generated repository follows until its owner chooses to.

**This file belongs to the template alone.** Initialisation deletes it from
every generated repository, whose own release notes are its changelog.

---

## [Unreleased]

> [!IMPORTANT]
> **Three changes switch something off in a repository that syncs this
> release.** 🔁 Intelligence Sync, 🔎 Research Freshness and 🚀 Preview Deploy
> now run on their schedule or trigger only once their word, `intelligence`,
> `research` or `preview`, is in the `EXTRAS` repository variable (**Settings >
> Secrets and variables > Actions > Variables**). Add the words for the ones
> you use before you merge the sync, or after it, and they carry on as before.

> [!NOTE]
> **Some of this release reaches a repository only through the
> `tannergolden/standards` release after v1.19.0**, published before this
> one: its CI takes `frontmatter: 'synced'`, its sync engine checks a folder
> this list keeps for the template alone, and its initialisation writes a new
> repository's README.

### Added

- **A new repository's own README.** The template's README describes the
  template, so it is now kept for the template alone, and initialisation
  writes each new repository's in its place from
  `docs/templates/Project-README.md`, with the repository's name as its title
  and its description on GitHub under that. A repository generated earlier
  keeps the README it has, and no sync touches it.
- **`validate-repository.py` warns a project with no tests of its own**: once
  `src/`, `packages/`, `lib/`, `cmd/`, `internal/`, `pkg/` or `crates/` holds
  code, a test must exist, in a test folder such as `tests/` or `spec/`, under
  a test name beside the code, or, in Rust, as an inline `#[test]`.
- **Two warnings for workflows that fail in silence**: a `push` or
  `workflow_run` trigger that names its branches in a workflow that follows the
  default branch, which stops starting the day another branch becomes the
  default, and a scheduled workflow 🚨 CI Failure Alerts does not watch, whose
  failures nobody hears of. These and the tests rule are warnings in a
  generated repository until the next major, when they fail its lint, and
  fail in the template now.
- **A warning for a manifest Dependabot does not cover.**
  `validate-repository.py` names each `package.json`, `pyproject.toml`,
  `go.mod`, `Project.toml`, `*.tf` and the like that no block of
  `.github/dependabot.yml` covers, by ecosystem and by folder, so a monorepo
  hears of every package left out and a block for one folder does not hide
  another. A warning that fails nothing.
- **🔬 Verify Stub Ceilings checks the secrets a stub names**, as it checks
  its inputs: a secret the called workflow does not declare fails the run
  before any job starts, so it is reported, and one the standards' next
  release declares is reported as waiting on it.
- **A Tests section in `AGENTS.md`**, kept current by 🔄 Template Sync: a
  project tests its own code in `tests/`, every part of it has tests, a change
  in behavior comes with one, and tests sit beside the code only where the
  language requires it. The test rule in the Changes section moves there.

### Changed

- **The extras ship switched off**, each turned on by its word in the `EXTRAS`
  variable, as the note above says: `markdown`, `intelligence`, `research` and
  `preview`. A dispatch from the Actions tab runs any of them once, word or
  not. The Markdown Kit's stub is yours, so a repository generated earlier
  keeps drawing its README until you add the switch yourself
  (`.github/markdown.md` says how), and a new one draws each night's redraw as
  a pull request.
- **Every stub runs on whichever long-lived branch is the default**, so a
  repository in its `Experimental` phase is checked on push like one in
  `Development`. A push to a topic branch starts nothing, as before: its pull
  request is checked.
- **The scheduled jobs keep an hour each**, on Mondays: 🔬 Verify Stub
  Ceilings at 01:00 UTC and 🔁 Intelligence Sync at 08:00, so no two start
  together.
- **🧹 Maintenance prunes the run history**, as the `prune-runs` task beside
  `prune`, and the separate `prune-runs.yml` goes: a sync deletes it where you
  left it unchanged.
- **CI fails on a broken frontmatter only in a document the template keeps
  current** (`frontmatter: 'synced'`): your own documents are checked and
  reported, and fail nothing.
- **The document templates are seeded once.** Their lines in
  `.github/template-sync` are switched off, under **Yours**, so a sync never
  rewrites a template you have fitted to this project.
- **`.github/scripts/test_gitignore.py` stays with the template.** It holds
  the template's own `.gitignore` choices, which yours may rightly differ
  from, so its line is switched off and it is no longer updated. Delete it if
  your `.gitignore` has moved on.
- **Pull requests target the default branch**, in `CONTRIBUTING.md` and the
  pull request template, whichever phase it is in, rather than `Development`
  always.
- **A new major of the standards stays out of Dependabot's monthly pull
  request**, which it would only hold back: 🎯 Standards Lifecycle's one
  issue remains the place to take it.
- **The README seed's note** now reads true in a README written from it:
  fill in each bracket, then delete the note.
- **Each stub passes its secrets by name**, never `secrets: inherit`, so a
  called workflow is handed only the secrets it reads, not every secret this
  repository holds. The secret scan's stub passes none, since it reads none.
- **The community health files are written the way the account's defaults
  in `tannergolden/.github` are**: the code of conduct, contributing guide,
  governance charter, security policy, support guide, pull request template
  and issue and discussion forms share their wording, layout and AI policy.
  Each keeps only what a repository made from this template has of its own:
  its git hooks and CI commands, its maintainers table, its private-repository
  vulnerability form and its language-neutral coding and tooling questions.
  The code of conduct is the Contributor Covenant 2.1, as there, and the
  Performance Report no longer asks for a backend region. A sync overwrites
  the ones you left alone. One you edited usually waits as a conflict, since
  nearly every section was rewritten: set your lines aside, restore the file
  to the template's version on the default branch, let the sync land, then add
  your lines back. `# keep mine` settles it too, but where the template moved
  a section it can leave that section in the file twice.
- **The CI Failure Alerts watch list has a place for your names**, directly
  under `workflows:`, and the template adds its own only at the end. If you
  added a name to the list, this one sync waits on that file: move your name
  to the top of the list when you settle it.
- **If you set `deploy-command` in `preview-deploy.yml`, this sync waits on
  that file.** Add `# keep mine: /.github/workflows/preview-deploy.yml` under
  **Your rules** in `.github/template-sync`, then add `preview` to `EXTRAS`.
- **The `ci` job keeps the template's commands**: its notes now say to add a
  project's own lint and test commands beside the validator and the scripts'
  tests, rather than in place of them, as they said before. If you replaced
  the two, put them back beside yours before you merge the sync: without
  them, the checks this release adds never run here.
- **🔄 Template Sync offers each release weekly**, on Monday at 11:00 UTC, as
  well as when you run it. It still only opens or updates one pull request on
  `chore/template-sync`, and nothing lands until you merge it; delete the
  `schedule:` in `.github/workflows/template-sync.yml` to keep it manual. The
  weekly run needs the setting that lets GitHub Actions open pull requests,
  or a `BOT_ACCESS_TOKEN`, as every sync does.
- **Links to the standards name `blob/v1/`**, not the `Development` branch, in
  every file the template ships: the document a link opens is the release the
  stubs run, and the standards' Cut Release now refuses to drop a document a
  release published, so a link keeps resolving when `v1` moves.
- **The tests rule holds only code to it.** A folder `.gitattributes` marks
  `linguist-documentation`, `linguist-generated` or `linguist-vendored`, such as
  a docs site's `src/`, is not code to `validate-repository.py`, and its message
  names where tests may live: a `tests/`, `test/` or `spec/` folder, or beside
  the code as `foo_test.go`, `foo.test.ts` or `test_foo.py`.
- **The layout is yours to reshape**, and one place says how: the new
  **🧭 Your Layout** section of `.github/template-sync.md`. Delete any folder,
  keep `docs/` and `assets/` hidden as `.docs/` and `.assets/`, or lay the
  project out as its tools expect. Those two hidden folders are the only moves a
  sync follows; a folder moved anywhere else reads as deleted, and its files stop
  syncing. With the standards release after v1.19.0, a file the template adds
  later to a folder you deleted, moved or switched off arrives switched off
  rather than bringing the folder back, and a `docs/` of your own beside `.docs/`
  no longer stops the hidden folder syncing. The template's sections of
  `AGENTS.md` and the contributing guide now name its folders as defaults that
  yield to your **Where things live**, and link nothing a repository may hide.
  `.gitignore` keeps archives and Keynote decks under `.assets/` as under
  `assets/`, and `.gitattributes` marks `.docs/` as documentation.

### Fixed

- **The source archive keeps `.github/`**, so OpenSSF Scorecard, which
  reads a repository from it, sees its workflows, `dependabot.yml` and
  `SECURITY.md` instead of scoring it as having none.
- **Cut Release refuses a version CHANGELOG.md has no entry for**, since
  every sync report links that entry as what the release asks of an owner.
  It runs only in the template.
- **The guides cover more of what an owner otherwise finds alone:** a
  Unity project moves `assets/` to `.assets/` or deletes it; pre-commit
  needs `core.hooksPath` unset, and Git LFS hooks written here are
  committed; a composite action keeps its scripts in its own folder; the
  Fit prompt removes a generator's own workflows and `dependabot.yml`; a
  job of your own gates nothing until a ruleset requires it; zizmor reads
  composite actions with `workflows-path: '.github/'`; and RubyGems, Hex,
  CPAN and LuaRocks need a publish job of your own. The README's Go example
  uses `go vet ./...`, which the runner has.
- **The validator reads ERB, MDX and Git LFS files correctly** and
  watches composite actions. A Rails `config/*.yml` with ERB control lines
  and an MDX hard line break pass, and a binary Git LFS stores passes in a
  clone that fetched it, as it does in CI. A composite action in
  `.github/actions/` pinned to a branch, one Dependabot does not cover, a
  `github.event.schedule` comparison naming no cron of the file's own, and
  a committed `.beam` file are warned of in a generated repository until
  the next major. The Dependabot menu lists every ecosystem the check can
  name.
- **The ignore file keeps game-engine plugins and covers more stacks.**
  Unity's `Assets/Plugins/` and `Assets/StreamingAssets/`, Unreal's
  `ThirdParty/` and Godot's `addons/` are put back, so their binaries are
  no longer dropped beside their committed `.meta` files. Ruby, PHP,
  Elixir, Perl and Lua build output, Bundler's `vendor/bundle/`, Composer's
  `auth.json`, Terraform plans, and Sphinx and Hugo build files are
  ignored. The `.env` block names the lines a framework such as Symfony
  adds to commit its defaults.
- **`.gitattributes` keeps encrypted files and engine files as written.**
  `*.enc` is kept byte for byte, Unity and Unreal files such as `*.meta`
  and `*.uproject` are left out of the whitespace rules, and the data
  note says when a CSV needs `-text`.
- **The checks and release stubs name what a compiled or mobile project
  needs:** `timeout-minutes`, a macOS runner, `lfs` and `submodules`,
  that tests run before the build, CodeQL's `build-mode: 'none'` and
  `languages`, a job of your own for an archive per platform, and which
  registries the publish step reaches.
- **The validator reads JVM, Swift, Zig and .NET layouts correctly.** A
  folder name inside a JVM package path, such as `com/example/docs/`, no
  longer hides code; an Android module's `app/src/` and SwiftPM's
  `Sources/` count as code folders; Zig's inline `test` blocks count as
  tests; a byte order mark no longer fails a JSON file; and an empty
  fixture is not taken for an executable. `settings.gradle`, `build.sbt`
  and `global.json` now ask for their Dependabot ecosystems, and the
  Dependabot menu lists pub, swift, sbt and dotnet-sdk.
- **The ignore file covers more stacks.** It adds .NET's `bin/Debug/`,
  `bin/Release/`, `TestResults/` and `*.nupkg`; Kotlin, IntelliJ and Scala
  tool folders; `compile_commands.json`; Android's `*.aab` and `.cxx/`,
  Xcode's `xcuserdata/` and `DerivedData/`, and Flutter's plugin lists; and
  the signing files `keystore.properties`, `key.properties` and
  `*.mobileprovision`. Go's `cmd/`, `internal/` and `pkg/` and vendored
  trees are put back at any depth, so a Go module in a subfolder keeps
  them, and `.gitattributes` marks vendored trees at any depth to match.
  `.bundle/` now ignores the folder's contents, so React Native can bring
  back `.bundle/config`.
- **The sync guide puts the fine-grained token first** for `BOT_ACCESS_TOKEN`,
  scoped to this repository, and says a classic token reaches every
  repository its owner can.
- **`checks.yml` names two more CI choices**: `node-version-file`, so a
  `.nvmrc` sets CI's Node.js version, and `.github/codeql/codeql-config.yml`,
  which CodeQL now reads for `paths-ignore`. Both need the standards release
  that brings them.
- **Three first-hour notes are corrected.** The README no longer says
  initialisation force-pushes a fork: it adds a commit there, and only when
  dispatched. `.github/TEMPLATE_INIT` lists every step of initialising by
  hand and says Apply Standards can switch Discussions on. The Fit prompt says
  how to bring in a project a framework generator made.
- **A project's own Prettier keeps the template's YAML as it is.**
  `.editorconfig` gives `.github/` YAML single quotes, which Prettier 3.6 and
  later read, so a default `prettier --write .` no longer rewrites 40 synced
  files. The auto-format stub says a project's own Prettier configuration is
  now used, and shows `prettier-config` and `format-command`.
- **Any dev container feature can be uncommented on its own.** The menu now
  sits above the Python entry, which stays last, so uncommenting one line no
  longer leaves two entries without a comma between them. The hooks README
  says how to keep the template's git hooks running under Husky or another
  hook manager, which takes `core.hooksPath` over when it installs.
- **The validator reads more JavaScript projects right.** `api-extractor.json`,
  `tslint.json`, `.oxlintrc.json` and `language-configuration.json` may hold
  comments, and any other `.json` file marked
  `linguist-language=JSON-with-Comments` in `.gitattributes` is read as JSONC,
  as the invalid-JSON message now says. The Dependabot warning no longer asks
  for a block for each member of a workspace whose root block covers `/`, or
  for a package.json in `dist/`, `build/` or `out/`, and it names `bun` where a
  `bun.lock` sits beside the manifest. The menu lists `deno`.
- **A Python project's own black, `ruff format` or `ruff check` no longer
  rewrites or fails the template's scripts.** Each opens with `# fmt: off`,
  and `.github/scripts/ruff.toml` keeps `ruff check` to its default rules
  there, so a script a formatter rewrote no longer waits as a conflict at the
  next sync.
- **R Markdown, Quarto and TSV files keep their trailing whitespace**: the
  validator no longer reports a hard break in an `.Rmd` or `.qmd` file, or an
  empty last field in a `.tsv`, and `.editorconfig` stops trimming them, with
  tabs for TSV. It also indents Julia with four spaces, as Julia's style guide
  does.
- **A Python project gets the advice it needs.** `src/README.md` and the Fit
  prompt say every folder in `src/` becomes a package with setuptools, and a
  package at the root is left out of the wheel. Dependabot's warning names
  `uv` where a `uv.lock` sits beside the manifest, and the menu lists `conda`.
  `checks.yml` names R, Julia and conda among the toolchains the runner lacks,
  and says the lint job asks a third-party action for a full commit SHA, as
  the validator's pin messages now do too.
- **`docs/README.md` said a sync keeps the document templates current and
  overwrites a folder README you reuse.** The templates are seeded once and
  never synced, and a reused README is merged, stopping on a conflict where you
  both changed the same lines.
- **The validator fails only what is wrong.** It accepted none of the
  comments `tsc --init` writes, a YAML tag of a tool's own (`!ENV`, `!Ref`,
  `!vault`), a Helm chart's templates, a Windows clone's line endings, a
  patch's trailing spaces, a Git LFS pointer, or a README mentioning its
  licence; each now reads as its tool does. A YAML value Python cannot build,
  such as the date `0000-00-00`, no longer crashes it with a traceback that
  names no file. A file nobody writes by hand is no longer held to the layout
  and parse rules: one `.gitattributes` marks `linguist-vendored`,
  `linguist-generated` or `-whitespace`, one under a `fixtures`, `testdata` or
  snapshot folder, and an SVG, test snapshot or source map. A finding of those
  rules ends by naming the marks.
- **A template generated from this one no longer runs the golden path's own
  jobs.** They check the `TEMPLATE_SOURCE` repository variable, which only
  the golden path sets, rather than whether the repository is a template.
- **The development container is named after your repository**, not
  `path`.
- **The checks stub shows how to install a project's dependencies.** CI
  installs none unless `setup-command` names the install, which nothing in a
  generated repository said; the stub now gives the line for npm, pnpm, Yarn,
  pip, uv, Bundler and Bun beside the Go example.
- **Every generated README points to the steps only a person can do**: the
  seed's note links What You Do By Hand, where the admin token, Apply
  Standards, CI's own commands and the licence are.
- **A kept-current stub no longer says it is yours to edit freely.** Its first
  line now says Template Sync keeps it current, so change only what this
  repository needs; `checks.yml` says its commands under `with:` are yours.
- **CI Failure Alerts escalate on Preview as well as the default branch**, so a
  failed 🚀 Preview Deploy opens an issue, and they run in the golden path
  template too, where a scheduled failure had opened nothing.
- **The General and Show and tell discussion forms work from the start.**
  `community.yaml` and `showcase.yaml` are now `general.yml` and
  `show-and-tell.yml`, the slugs of categories every repository begins with,
  so five forms work as soon as Discussions is on. If you made a Community or
  Showcase category, keep the old file when the sync pull request removes it.
- **Every discussion form now ends in `.yml`**, the extension GitHub documents
  for `.github/DISCUSSION_TEMPLATE/` and the one the account's default forms
  use. The sync pull request moves each form, keeping any edit you made to it.
- **The issue chooser no longer says no workflow can switch Discussions on**:
  🎯 Apply Standards does.
- **Two notes named "⚖️ Apply Standards"**, which is 🎯 Apply Standards.
- **A reporter can ask for a private security contact before private reporting
  is on.** SECURITY.md sent them to open an issue holding nothing but a title,
  which blank issues being off made impossible; the new 🔒 Security Contact
  Request form asks for a confirmation and nothing else.
- **Quick Start names what a first pull request needs**: a `<type>/<topic>`
  branch, a Conventional title and a sign-off on every commit, with the four
  commands that make one from a clone.
- **Quick Start says to clone after initialisation.** It rewrites the first
  commit, so a clone made before it ran diverged from the remote with nothing
  to say why; the README and `.github/TEMPLATE_INIT` now name the one
  `git pull --rebase` such a clone needs.
- **A person named Claude, Devin or Gemini can commit.** The commit-msg hook
  matched any word of an author's name or address against product names; it
  now takes an identity for an AI's only when the whole name is a product's
  or the address is one an agent commits from, as the standards do.
- **`.gitignore` no longer drops source named like build output.** A Java,
  Kotlin, Scala or Groovy package called `build`, `dist`, `target`, `out` or
  `obj`, ASP.NET's `wwwroot/lib/`, Go's `cmd/`, `internal/` and `pkg/`, and
  trees vendored whole in `vendor/` or `third_party/` are tracked, with secrets
  inside them still ignored. Output under `src/`, such as a .NET project's
  `obj/`, stays ignored. It also
  ignores what JavaScript frameworks and hosts, Django, Streamlit, R, Julia,
  CMake, vcpkg, Swift, Dart, Haskell, Zig, Nim, PlatformIO and Godot write,
  Wrangler's `.dev.vars` and R's token files among them, and keeps test
  fixtures and 3D models that share an output's extension.
- **`.gitattributes` checks text out with LF everywhere**, as `.editorconfig`
  asks, so a script with no extension no longer arrives with CRLF on Windows
  and fails in the dev container. Lockfiles lose `-diff`, which hid them from
  the secret scan and `git grep`, and fifteen more are marked generated.
  Vendored trees are kept byte for byte (`-text`), Yarn's own files are marked,
  a commented line shows how to keep a folder of data, and the hunk headers
  name only drivers git has.
- **`.editorconfig` indents GDScript and every makefile with tabs**, which
  both require.
- **The discussion forms' README counts three** that shape a category from
  the start, not four.
- **The contributing guide called the stub check daily**; it runs on each
  workflow change and every Monday, and its own findings no longer say daily
  either.
- **🔬 Verify Stub Ceilings warns where it failed for nothing a run would
  feel.** A stub that grants more than the called job asks for still starts,
  so it is a warning, and a standards release that narrows a job no longer
  turns the check red everywhere until each repository syncs. A stub 🔄
  Template Sync could not deliver, waiting on a token that can change
  workflow files, warns and names the token rather than failing.

## [1.5.0] - 2026-12-03

> [!NOTE]
> **Some of this release reaches a repository only through
> `tannergolden/standards` v1.19.0**, released just before this one: its
> 🔄 Template Sync engine syncs one section of a file, which brings the
> `AGENTS.md` sections, and keeps a hidden `.docs/` or `.assets/` syncing
> where it lives.

### Added

- **This README, drawn by the Markdown Kit** in the `blackprint` with the
  holidays on: its header, a placard for each repository a generated one runs
  on, its trophy case and its footer. The stub and the settings,
  `.github/workflows/markdown.yml` and `.github/markdown.yaml`, are seeded once
  and never synced, so each repository keeps the theme its owner chooses;
  `.github/markdown.md`, kept current, says how to change it. Initialisation
  deletes the kit's lock, `.github/markdown.lock.json`, so each trophy case
  keeps a history of its own.
- **Golden Path prompts for staying current and following the standards**,
  in `docs/Prompts.md`, with an index at the top of the template's section:
  Get Ready For A Template Sync and Review A Template Sync Pull Request
  around each sync you run, Bring In The Latest Agent Rules for the pull
  request 🔁 Intelligence Sync opens, and ten read-only audits of a
  repository against `tannergolden/standards`, from Check This Repository
  Against The Standards to Check What Is Left To Do By Hand.
- **An `AGENTS.md`, written by 🔁 Intelligence Sync**, which now runs in the
  template as in any repository: the universal rules between the
  `INTELLIGENCE` markers, empty sections for your own, and two sections the
  template keeps between `TEMPLATE-SYNC` markers. **Research** says that
  research reports go in `docs/technical/research/`, unless the repository's
  own sections send research of a kind elsewhere, and that a research request
  is done only when its report is filed. **Synced files** tells an agent never to bring a synced file up
  to date by hand, or edit inside a machine's markers, and points it at
  `docs/Synced-Files.md`. 🔄 Template Sync keeps both sections current and
  never touches a line around them; a repository whose own `AGENTS.md` came
  first takes each one under the heading it follows here. That needs the
  engine in `tannergolden/standards` that syncs one section of a file, so it
  reaches a repository once a standards release with it moves `v1`.
- **`docs/Synced-Files.md`**, beside `docs/Prompts.md`: every file kept
  current from another repository, by which sync, which part of each is
  yours, and what to check before editing one, with a section for agents.
  The template keeps everything between its `TEMPLATE-SYNC` markers current;
  the section after it, for anything this repository takes from elsewhere on
  its own, is yours.
- **A `docs/` or `assets/` kept hidden as `.docs/` or `.assets/` keeps
  syncing**, once the same standards release moves `v1`: each file is synced
  where the repository keeps it, and no sync brings the visible folder back.
  🔎 Research Freshness reads `.docs/technical/research/` too.
- **`docs/technical/research/`**, the folder every research report is filed
  in, with a README that logs each report and the date it was last verified.
- **🔎 Research Freshness**, in `.github/workflows/research-freshness.yml`,
  with `.github/scripts/research-freshness.py` and its tests. Every Monday it
  opens one issue listing each report verified over three months ago or never
  dated, keeps that issue current, and closes it once none is left; where
  issues are turned off, it lists them in the run's summary with a warning,
  and the run still passes. Like any workflow file, it waits on a
  `BOT_ACCESS_TOKEN` in a sync.
- **A Research Anything prompt** in `docs/Prompts.md`: researched from cited
  sources, and filed as a report the next question can reuse.
- **A Templates section in `AGENTS.md`**, which 🔄 Template Sync puts in every
  generated repository's own file after Research: an agent writes a document
  from the template in `docs/templates/` that is for it, files the copy in the
  `docs/` folder it belongs in, fills it in whole, and never edits a template
  to do a task. The templates README says the same, in place of the
  convention that had an agent file an Implementation Plan before any
  non-trivial change.

### Changed

- **A pull request holds one goal**, with a commit per task, under 2,000
  changed lines unless a maintainer agrees, in the pull request template and
  the contributing guide, in place of one intent under 300 lines and 10 files.
  Lockfiles do not count, and the standards' size labeler tags
  `size: extra large` at 2,000.
- **A branch is named for its commit type**, so a fix goes on `fix/<topic>`,
  not `bugfix/<ticket>`, in the pull request template and the contributing
  guide.
- **The Research Log template calls a report stale after three months**, not
  six, and points at the folder this template now ships.
- **Dependabot opens one pull request a month**, not one per ecosystem: the
  workflows, the development container and the scripts' requirements join a
  multi-ecosystem group, `dependencies`, which holds the monthly schedule and
  the `build` commit prefix. A major update in it holds that month's pull
  request for a person. An ecosystem you added to `.github/dependabot.yml`
  keeps a pull request of its own until it joins the group: give it
  `multi-ecosystem-group: 'dependencies'` and `patterns: ['*']`, and take out
  its `schedule` and `commit-message`, which Dependabot refuses on a member.

### Removed

- **`.vscode/`**, with its settings, extension recommendations and README.
  An editor's settings and extensions are each project's own choice, and a
  template that ships them chooses for every repository built from it. A sync
  removes the copies a repository never changed and keeps any it did; to keep
  the template's as they are, put a `#` in front of their three lines in
  `.github/template-sync` before you run it. `.gitignore` still keeps a
  repository's personal VS Code files out, and lets the four a team shares in.

## [1.4.1] - 2026-10-25

> [!NOTE]
> **Most of this release's updates work through `tannergolden/standards`**,
> and reached every repository on `@v1` with its v1.18.0, released just before
> this one: every action the shared workflows pin, and a `timeout-minutes`
> input on the 🧪 Lint, Test & Build job for a suite that runs close to its
> fifteen minutes.

### Changed

- **The development container takes `common-utils` 2**, the feature's current
  major, in place of 1.
- **`scorecard.yml` and `verify-stubs.yml` pin the actions' current
  releases**: harden-runner 2.22.2, codeql-action's upload-sarif 4.39.1 and
  setup-python 7.1.0, as Dependabot proposed in every repository generated
  from this template.

## [1.4.0] - 2026-10-25

> [!NOTE]
> **These changes work through `tannergolden/standards`**, not through this
> template, and reached every repository on `@v1` with its v1.17.0, released
> just before this one:
>
> - the secret scan passing a merge queue, and the Actions event policy for
>   the governance stub;
> - initialisation removing the Vulnerability Report issue form from a
>   public repository;
> - CI and 🏷️ Cut Release installing the scripts' requirements before they
>   run them;
> - trusted publishing to npm and crates.io, the licence attached to each
>   release, and the summary prompt at the top of drafted release notes;
> - Dependency Review as a required check, and every required check accepted
>   from GitHub Actions alone, once 🎯 Apply Standards reapplies the rulesets.

_(New repositories only)_ marks a file seeded once, which a sync never brings
to a repository that already exists. _(Template only)_ marks one that
initialisation deletes.

### Added

- **🔁 Intelligence Sync** (`intelligence-sync.yml`): every Monday it proposes
  the shared agent rules from `tannergolden/intelligence` as one pull request,
  which lands only when you merge it. It is silent in the template itself.
- **`docs/Prompts.md`**: the Golden Path's prompts, kept current by a sync,
  and a section for this repository's own prompts that the template never
  changes. It holds the prompts for fitting a project into the scaffold and
  for using your account's community health files.
- **🛡️ OpenSSF Scorecard** (`scorecard.yml`): a weekly supply-chain score on
  public repositories, with its findings filed under code scanning.
- **Git hooks** in `.github/scripts/hooks/`: `commit-msg` checks the
  Conventional Commit header, the `Signed-off-by:` trailer and the author as
  CI does, and `pre-commit` scans staged changes with gitleaks when it is
  installed. The development container switches them on, and `test_hooks.py`
  holds them to CI's rules.
- **`.github/VULNERABILITY_REPORT.yml`**, the form for private vulnerability
  reports, and **`.github/ACCESSIBILITY.md`**.
- **A Maintainers table** in `GOVERNANCE.md`, which the code of conduct and the
  security policy now send people to.
- **Seeds** for a runbook, incident response, a threat model, a dependency
  policy, getting started, a roadmap, a glossary, the release process,
  release verification, an architecture overview and the project's own
  README, under `docs/templates/`.
- **`.github/scripts/requirements.txt`**, pinning the scripts' one dependency,
  PyYAML, by version and hash. Every install of it requires the hashes.
- **A placeholder check** in the repository validator: once initialised, a
  contact link still naming the owner-and-repository placeholder, or a
  CODEOWNERS rule naming `@your-org/your-team`, fails the `ci` check.
- **A footer check** in the repository validator: a document whose footer
  names its licence, or links it any way but `[LICENSE](/LICENSE)` from the
  repository root, fails the `ci` check, here and in every generated
  repository, so no page goes stale when the licence changes.
- **A compiled-code check** in the repository validator: an executable, a
  library, a compiled class, Python bytecode or a Java archive committed
  anywhere fails the `ci` check, recognised by its contents rather than its
  name. A binary the project must keep is marked `reviewed-binary` in
  `.gitattributes`, and the Gradle and Maven wrapper jars pass.
- **`merge_group` triggers** on every required check, so a merge queue gets a
  result from each.
- **Dependabot** for the development container and the scripts'
  requirements, a group for security updates, and an explicit three-day
  cooldown.
- **ADR-0001**, the decision to keep decision records _(new repositories
  only)_.
- **SPDX headers** on every repository script and test.
- A note in the preview deploy stub that a repository created after 15 July
  2026 signs its OIDC tokens with an immutable subject.
- `.git-blame-ignore-revs` _(new repositories only)_, a commit message
  template, and this changelog _(template only)_.
- The seven documentation folders the standards keep, each with a README.
- **`examples/`**, for runnable examples of the project in use, reserved like
  `packages/` and `benchmarks/` until the project needs it _(new repositories
  only)_. The prompt for fitting a project into the scaffold names it beside
  them.

### Changed

- **The required `pr` check runs on `pull_request`**, and on `merge_group`,
  instead of `pull_request_target`, which GitHub's default policy blocks in a
  public repository without an event policy from 2 December 2026 at the
  latest. Only the pull request triage and the first-time welcome still use
  it.
- **The checks run in the template itself.** `ci`, `secrets`, `codeql`,
  `lint` and `pr` are no longer silent there, so what ships is checked before
  it reaches a generated repository.
- **The guards name this template alone.** Each job that is silent in the
  golden path template names only `path` in its `if:`, and the workflow
  comments, the README and the Template Sync guide say the same. A generated
  repository's jobs run exactly as before.
- **Release pruning is a decision, not a side effect.** The `prune` task of
  📦 Release runs only when dispatched, and previews by default.
- **The code of conduct** is adapted from Contributor Covenant 3.0. Its
  reporting route starts with a maintainer's private contact, since
  **Report content** reaches maintainers only in a public repository an
  organization owns.
- **The security policy** describes the project rather than the template: a
  fallback when private reporting is off, response times a solo maintainer
  can keep, scope, safe harbour, and an end-of-support rule.
- **The governance rules** say who holds administrative access on a personal
  account, that the shipped rulesets exempt admins, and how to keep a
  workflow or a bot token from supplying a required review.
- **Footers name no licence.** Each links to `LICENSE` from the repository
  root, so a repository that chooses a different licence edits nothing else,
  and a document copied to another folder, as every seed is, still reaches it.
- The development container installs Python and the scripts' requirements,
  and gitleaks from Ubuntu's archive, so the `pre-commit` hook scans what is
  staged.
- **The secrets table** in `.github/workflows/README.md` gives every secret
  an expiry or a rotation, says npm and crates.io publish without a token
  once a package has its first version, and says PyPI still needs its token.
  The release stub's `package` job says the same.
- The required checks are listed with Dependency Review wherever the
  documents name them.
- The README points at the project README seed, and at the standards'
  checklist for making a repository public.
- 🔬 Verify Stub Ceilings installs the pinned requirements before it runs,
  and runs when the checker or its requirements change.
- The CI failure alert watches the Scorecard workflow, and starts only for
  runs on Development.
- The contributing guide, the pull request template and the tooling form are
  consistent with each other and language neutral, and the contributing guide
  says how AI-assisted contributions are handled.
- The discussion forms' README says which categories GitHub creates, and how
  to add one for each other form.
- Hidden keyword lists dropped from the documents' frontmatter.
- **The required `pr` check has a workflow of its own**, `semantic-pr.yml`.
  Beside the triage in `governance.yml`, which runs on `pull_request_target`,
  it was listed a second time, skipped, on every pull request. If you keep a
  `governance.yml` of your own, delete its `pr` job, or the check runs twice.

### Removed

- `.github/DISCUSSION_TEMPLATE/polls.yaml`: GitHub applies no form to a poll.
  A sync removes it where it was never changed.
- `docs/introduction/Integrating-Your-Project.md` and
  `docs/introduction/Using-Your-Account-Defaults.md`, whose prompts moved into
  `docs/Prompts.md`. A repository that already has them keeps its copies.

### Fixed

- `.gitignore` no longer drops the Gradle and Maven wrapper jars, archives and
  Keynote decks under `assets/`, a folder named `env` on a case-insensitive
  file system, or a `downloads/` folder below the root. It now ignores
  Terraform state and variables, keystores, private keys, credential stores,
  `.envrc` and the common tool caches.
- The issue chooser's comments no longer contradict each other about who
  replaces the Discussions link.
- The security policy promised 90 days for a medium severity fix, beyond the
  60 days the OpenSSF Best Practices badge allows.
- The Source Code seed recommended a `lib/` layer that `src/` does not ship
  and no other document names. It now has the three layers `src/` has, with
  the rules `src/README.md` gives them.
- The technical documents' README named five of the six areas the fill-in
  standards lay out, leaving out `benchmarks/`.
- The workflow comments, the seeds and the Template Sync guide no longer
  misstate which jobs run in a template, what a release carries, what
  initialisation rewrites, or whether a sync pull request's checks run.
- The folder READMEs said 🗂️ Machined Indexes redraws their logs after every
  push. It runs after a push to the default branch.
- **Each check shows once on a pull request.** A push to a pull request's
  branch, and the branch's creation, started a second run of 🚦 Checks,
  🔄 Template Sync, 🎯 Standards Lifecycle, 🗂️ Machined Indexes,
  🖌️ Code Style Formatter, 🛡️ OpenSSF Scorecard and 🔬 Verify Stub Ceilings
  whose every job skipped, and each skipped job showed on the pull request
  beside the real one. A push now starts them on `Development` alone, and
  🎯 Standards Lifecycle no longer starts on `create`. The push triggers name
  the default branch, as 🚨 CI Failure Alerts' filter does: rename
  `Development` and rename it there too.

### Security

- Initialisation removes the Vulnerability Report issue form from a public
  repository, where an issue would publish the report, and the repository
  validator fails a repository made public later that still carries it.
- The `pr` job in `semantic-pr.yml` no longer grants `statuses: write`. The
  standards stopped asking for it in v1.17.0: the semantic title check
  writes no commit status, and a grant it never uses would let the
  third-party action post a status under any name, a required check's
  included.

## [1.3.0] - 2026-10-19

The notes for 1.3.0 and every earlier release were not kept: this release's
page was generated with no entries, and earlier pages were pruned. The commit
history up to
[`bbc8bba`](https://github.com/tannergolden/path/commit/bbc8bba9fe8d1374a199d3e93a45c5ec7825a1a7),
where `v1.3.0` was cut, is the record.

[Unreleased]: https://github.com/tannergolden/path/compare/v1...Development
[1.5.0]: https://github.com/tannergolden/path/releases/tag/v1.5.0
[1.4.1]: https://github.com/tannergolden/path/releases/tag/v1.4.1
[1.4.0]: https://github.com/tannergolden/path/releases/tag/v1.4.0
[1.3.0]: https://github.com/tannergolden/path/tree/bbc8bba9fe8d1374a199d3e93a45c5ec7825a1a7

---

<div align="center">

**Read what changed before you take it.**

[↑ Back to Top](#top)

<br />

Built with ❤️ by the Engineering Team. Distributed under the terms in [LICENSE](/LICENSE).

</div>
