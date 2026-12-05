<!--
title: '🔬 REPOSITORY SCRIPTS'
description: 'The checks this repository runs on its own configuration, and the tests that guard them.'
type: index
-->

<div align="center">

# 🔬 REPOSITORY SCRIPTS

<a name="top"></a>

**The checks a new repository runs before it has any code of its own.**

_The first gates you have, every one under test._

</div>

---

## 💡 What This Folder Is For

A new repository has no source code to lint, but it already has configuration
that decides how it behaves: workflows, Dependabot, forms, editor settings. A
typo in any of them breaks something quietly. The scripts here check those files
from the first commit, and the tests beside them check the scripts.

They live under `.github/` so the root of the repository stays yours. Each needs
only Python 3, plus the one package pinned in
[`requirements.txt`](requirements.txt), PyYAML, for the ones that read YAML.

Your project's Python tools leave them alone. Each script opens with
`# fmt: off`, so black and `ruff format` keep it as the template wrote it, and
[`ruff.toml`](ruff.toml) holds `ruff check` to its default rules here, whatever
your own configuration selects. A rewritten script would only wait as a
conflict at the next 🔄 Template Sync.

[`hooks/`](hooks/README.md) holds the git hooks that run the commit-message,
sign-off and secret checks on your machine before a commit exists, so a pull
request is not the first place you hear about them.

---

## 📝 File Log

<!-- AUTO-INDEX:BEGIN dir=. style=log -->

| Entry                                                                | Purpose                                                                                                                                                                                                           |
| :------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`hooks/`](hooks/README.md)                                          | The git hooks this repository ships, what each catches before a commit is recorded, and how to switch them on.                                                                                                    |
| [`README.md`](README.md)                                             | This file.                                                                                                                                                                                                        |
| [`requirements.txt`](requirements.txt)                               | The Python packages the scripts beside this file need, and nothing else.                                                                                                                                          |
| [`research-freshness.py`](research-freshness.py)                     | List the research reports that have gone stale.                                                                                                                                                                   |
| [`ruff.toml`](ruff.toml)                                             | The template's scripts keep to ruff's default rules, whatever this project's own ruff configuration selects: ruff reads the configuration nearest a file, so this one wins for everything under .github/scripts/. |
| [`test_gitignore.py`](test_gitignore.py)                             | Tests for this repository's .gitignore.                                                                                                                                                                           |
| [`test_hooks.py`](test_hooks.py)                                     | Tests for the git hooks in .github/scripts/hooks/.                                                                                                                                                                |
| [`test_research_freshness.py`](test_research_freshness.py)           | Tests for the stale research check.                                                                                                                                                                               |
| [`test_validate_repository.py`](test_validate_repository.py)         | Tests for the repository validator.                                                                                                                                                                               |
| [`test_verify_standards_copies.py`](test_verify_standards_copies.py) | Tests for the check that holds the template's copies to the standards.                                                                                                                                            |
| [`test_verify_stub_ceilings.py`](test_verify_stub_ceilings.py)       | Tests for the stub ceiling checker.                                                                                                                                                                               |
| [`validate-repository.py`](validate-repository.py)                   | Validate this repository's own configuration.                                                                                                                                                                     |
| [`verify-standards-copies.py`](verify-standards-copies.py)           | Check the copies this template keeps of what tannergolden/standards decides.                                                                                                                                      |
| [`verify-stub-ceilings.py`](verify-stub-ceilings.py)                 | Check every stub's permission ceiling against the workflow it calls, and every input and named secret it passes.                                                                                                  |

<!-- AUTO-INDEX:END -->

🗂️ Machined Indexes redraws this log after every push to the default branch,
from each docstring. Who runs them:

- `checks.yml` runs `validate-repository.py` as the `ci` job's `lint-command`,
  and every `test_*.py` here as its `test-command`. That discovers a test
  added beside a new script without anyone remembering to list it.
- `verify-stubs.yml` installs `requirements.txt` and runs
  `verify-stub-ceilings.py` and, in the template alone,
  `verify-standards-copies.py`, which initialisation deletes elsewhere.
- `cut-release.yml` runs `validate-repository.py` before it tags a release, so
  a release the validator fails is refused. In the template, that includes a
  change to the owner's half of `docs/Prompts.md`.
- Git runs the hooks in `hooks/` once `core.hooksPath` points at them, which
  the development container does for you; `test_hooks.py` holds them to the
  same rules CI applies.

> [!NOTE]
> **The tests keep their underscores on purpose.** `unittest` imports each
> `test_*.py` as a module, and a module name cannot contain a hyphen, which is
> the one exception the naming standard allows. The scripts are run as files,
> so their names are hyphenated like everything else.

---

## 🚀 Running Them Locally

From the root of the repository:

```bash
python3 -m pip install --require-hashes --requirement .github/scripts/requirements.txt
python3 .github/scripts/validate-repository.py
python3 -m unittest discover -s .github/scripts -p 'test_*.py'
```

And once per clone, to have git run the hooks:

```bash
git config core.hooksPath .github/scripts/hooks
```

`verify-stub-ceilings.py` and `verify-standards-copies.py` also need the
standards checked out at `v1` in `.standards/`, which `verify-stubs.yml` does
before it runs them.

Once `lint-command` points at your project's real linter, the validator can stay
as a second gate or go. What it checks stays true either way.

---

<div align="center">

**Configuration checked from the first commit, and the checkers checked too.**

[↑ Back to Top](#top)

<br />

Built with ❤️ by the Engineering Team. Distributed under the terms in [LICENSE](/LICENSE).

</div>
