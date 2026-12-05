<!--
title: '🧪 TESTS'
description: 'The test suites, from isolated units to whole user journeys, and how CI comes to run them.'
type: index
-->

<div align="center">

# 🧪 TESTS

<a name="top"></a>

**The test suites, one folder for each layer of the pyramid.**

_Many fast tests. Few slow ones._

</div>

---

## 💡 What This Folder Is For

This scaffold ships without tests on purpose. Wire your framework of choice
into the `test-command` that
[`.github/workflows/checks.yml`](../.github/workflows/checks.yml) runs on every
pull request. Today that command runs the tests for `.github/scripts/`, so keep
them in it when you add your own. Once a code folder such as `src/`, `lib/`
or `cmd/` holds code,
[`validate-repository.py`](../.github/scripts/validate-repository.py) warns,
and from the next major fails, until a test is here, or beside the code where
its language requires it.

The binding standard is the canonical
[Testing Strategy](https://github.com/tannergolden/standards/blob/v1/docs/distribution/Testing-Strategy.md);
the fill-in standards under `docs/templates/technical/testing/` are seeded for
your own conventions inside it.

This directory is **yours from the first commit**. Nothing here syncs, and
nothing upstream will ever write to it or delete from it: 🔄 Template Sync
leaves this whole folder to you, this README included.

---

## 📝 File Log

<!-- AUTO-INDEX:BEGIN dir=. style=log -->

| Entry                                   | Purpose                                                                                                         |
| :-------------------------------------- | :-------------------------------------------------------------------------------------------------------------- |
| [`e2e/`](e2e/README.md)                 | End-to-end tests: whole user journeys driven against a running system, gating promotion to Preview and Release. |
| [`integration/`](integration/README.md) | Integration tests: checks that cross a real boundary such as a database, the filesystem, or an HTTP service.    |
| [`unit/`](unit/README.md)               | Unit tests: fast, isolated checks of one piece of logic each, run on every push.                                |
| [`README.md`](README.md)                | This file.                                                                                                      |

<!-- AUTO-INDEX:END -->

🗂️ Machined Indexes redraws this log after every push to the default branch.
Each suite logs its own files.

---

<div align="center">

**Catch it at the lowest level that can catch it.**

[↑ Back to Top](#top)

<br />

Built with ❤️ by the Engineering Team. Distributed under the terms in [LICENSE](/LICENSE).

</div>
