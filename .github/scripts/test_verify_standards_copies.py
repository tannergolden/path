#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tanner Golden
# SPDX-License-Identifier: MIT
"""Tests for the check that holds the template's copies to the standards.

WHY THIS EXISTS. The check compares files in two repositories, and a reader
that silently finds nothing passes every comparison. Each test builds both
sides in a temporary folder, so it proves the check sees a drift, not only
that today's copies agree.

Run it:

    python3 .github/scripts/test_verify_standards_copies.py
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import pathlib
import tempfile
import textwrap
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / 'verify-standards-copies.py'
_spec = importlib.util.spec_from_file_location('verify_standards_copies', SCRIPT)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

TYPES = 'feat,fix,docs'
TABLE = textwrap.dedent('''\
    | Workflow, job                 | Recommended (UTC) | Why that slot |
    | :---------------------------- | :---------------- | :------------ |
    | `markdown.yml` (kit)          | Daily, 00:00      | Nightly       |
    | `checks.yml`, weekly sweep    | Weekly, Mon 03:00 | The sweep     |
    | `offline-sources.yml` (vault) | Weekly, Mon 10:00 | Elsewhere     |

    | Trigger               | Workflows    |
    | :-------------------- | :----------- |
    | Push and pull request | `checks.yml` |
''')


def write(root: pathlib.Path, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(textwrap.dedent(text), encoding='utf-8')


class Fixture(unittest.TestCase):
    """A template and its standards that agree, for each test to break one way."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / 'template'
        self.standards = self.root / '.standards'
        write(self.standards, check.STANDARD_TYPES, f'DEFAULT_TYPES = (\n    "{TYPES}"\n)\n')
        write(self.standards, check.STANDARD_LABELS, """\
            - name: 'type: bug'
              color: 'd73a4a'
            - name: 'status: needs triage'
              color: 'fbca04'
            - name: 'automated'
              color: 'ededed'
        """)
        write(self.standards, check.SCHEDULE_TABLE, TABLE)
        write(self.root, check.HOOK, "TYPES = ('feat', 'fix',\n         'docs')\n")
        write(self.root, check.COMMIT_TEMPLATE, '# Types: feat fix docs\n')
        write(self.root, '.github/ISSUE_TEMPLATE/Bug-Report.yaml', """\
            name: Bug
            labels:
              - 'status: needs triage'
              - 'type: bug'
        """)
        write(self.root, '.github/workflows/markdown.yml', """\
            on:
              schedule:
                - cron: '0 0 * * *'
        """)
        write(self.root, '.github/workflows/checks.yml', """\
            on:
              push:
              schedule:
                - cron: '0  3 * * 1'
            jobs:
              note:
                steps:
                  - run: gh issue create --label automated; echo done
        """)

    def problems(self) -> list[str]:
        return check.problems(self.root, self.standards)


class TestAgreement(Fixture):
    def test_copies_that_agree_raise_nothing(self) -> None:
        self.assertEqual(self.problems(), [])

    def test_order_does_not_matter_for_types(self) -> None:
        write(self.root, check.COMMIT_TEMPLATE, '# Types: docs feat fix\n')
        self.assertEqual(self.problems(), [])


class TestTypes(Fixture):
    def test_a_type_the_standards_dropped_is_named(self) -> None:
        write(self.root, check.HOOK, "TYPES = ('feat', 'fix', 'docs', 'wip')\n")
        [problem] = self.problems()
        self.assertIn(check.HOOK, problem)
        self.assertIn('extra wip', problem)

    def test_a_type_the_standards_added_is_named(self) -> None:
        write(self.standards, check.STANDARD_TYPES, 'DEFAULT_TYPES = "feat,fix,docs,security"\n')
        found = self.problems()
        self.assertEqual(len(found), 2, found)  # the hook and the commit template
        self.assertTrue(all('missing security' in problem for problem in found))

    def test_a_copy_the_check_cannot_read_is_a_problem_not_a_pass(self) -> None:
        write(self.root, check.COMMIT_TEMPLATE, '# Pick a type from the list.\n')
        [problem] = self.problems()
        self.assertIn('names no commit types', problem)

    def test_standards_without_a_type_list_are_a_problem(self) -> None:
        write(self.standards, check.STANDARD_TYPES, 'TYPES = "feat"\n')
        self.assertIn('no DEFAULT_TYPES', self.problems()[0])


class TestLabels(Fixture):
    def test_a_form_label_the_standards_do_not_write_is_named(self) -> None:
        write(self.root, '.github/ISSUE_TEMPLATE/Bug-Report.yaml', "labels: 'type: bug, bug'\n")
        [problem] = self.problems()
        self.assertIn('`bug`', problem)
        self.assertIn('.github/ISSUE_TEMPLATE/Bug-Report.yaml', problem)

    def test_dependabot_and_release_labels_are_read(self) -> None:
        write(self.root, '.github/dependabot.yml', """\
            updates:
              - package-ecosystem: 'pip'
                labels: ['dependencies']
        """)
        write(self.root, '.github/release.yml', """\
            changelog:
              exclude:
                labels: ['wontfix']
              categories:
                - title: Everything
                  labels: ['*']
        """)
        found = ' '.join(self.problems())
        self.assertIn('`dependencies`', found)
        self.assertIn('`wontfix`', found)
        self.assertNotIn('`*`', found)

    def test_a_label_handed_to_gh_in_a_stub_is_read(self) -> None:
        write(self.root, '.github/workflows/notes.yml',
              """jobs: {a: {steps: [{run: "gh pr edit 1 --add-label 'status: stale'"}]}}\n""")
        [problem] = self.problems()
        self.assertIn('`status: stale`', problem)

    def test_a_label_read_from_a_variable_is_not_a_copy(self) -> None:
        write(self.root, '.github/workflows/notes.yml',
              """jobs: {a: {steps: [{run: 'gh issue create --label "$LABEL"'}]}}\n""")
        self.assertEqual(self.problems(), [])


class TestSchedules(Fixture):
    def test_a_cron_off_its_slot_is_named(self) -> None:
        write(self.root, '.github/workflows/markdown.yml', "on:\n  schedule:\n    - cron: '0 1 * * *'\n")
        [problem] = self.problems()
        self.assertIn('markdown.yml runs at `0 1 * * *`', problem)
        self.assertIn('`0 0 * * *`', problem)

    def test_a_scheduled_workflow_the_table_does_not_list_is_named(self) -> None:
        write(self.root, '.github/workflows/nightly.yml', "on:\n  schedule:\n    - cron: '0 11 * * 1'\n")
        [problem] = self.problems()
        self.assertIn('nightly.yml runs on a schedule the standards\' table gives no slot', problem)

    def test_a_workflow_that_lost_its_schedule_is_named(self) -> None:
        write(self.root, '.github/workflows/markdown.yml', 'on:\n  workflow_dispatch:\n')
        [problem] = self.problems()
        self.assertIn('markdown.yml has no schedule', problem)

    def test_a_row_for_a_workflow_this_template_does_not_ship_is_ignored(self) -> None:
        self.assertNotIn('offline-sources.yml', ' '.join(self.problems()))

    def test_the_slots_read_as_crons(self) -> None:
        self.assertEqual(check.recommended(self.standards), {
            'markdown.yml': '0 0 * * *', 'checks.yml': '0 3 * * 1', 'offline-sources.yml': '0 10 * * 1'})


class TestMain(Fixture):
    def run_main(self) -> tuple[int, str]:
        out = io.StringIO()
        cwd = os.getcwd()
        os.chdir(self.root)
        try:
            with contextlib.redirect_stdout(out):
                code = check.main()
        finally:
            os.chdir(cwd)
        return code, out.getvalue()

    def test_agreement_passes(self) -> None:
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn('match the standards at v1', out)

    def test_a_drift_the_default_branch_shares_is_a_mistake(self) -> None:
        write(self.root, check.HOOK, "TYPES = ('feat', 'fix')\n")
        latest = self.root / '.standards-latest'
        write(latest, check.STANDARD_TYPES, f'DEFAULT_TYPES = "{TYPES}"\n')
        write(latest, check.STANDARD_LABELS, (self.standards / check.STANDARD_LABELS).read_text())
        write(latest, check.SCHEDULE_TABLE, TABLE)
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('A copy of the standards drifted', out)

    def test_a_drift_the_default_branch_already_fixed_waits_on_a_release(self) -> None:
        # The template took a type the standards' default branch already
        # takes and v1 does not yet.
        write(self.root, check.HOOK, "TYPES = ('feat', 'fix', 'docs', 'perf')\n")
        write(self.root, check.COMMIT_TEMPLATE, '# Types: feat fix docs perf\n')
        latest = self.root / '.standards-latest'
        write(latest, check.STANDARD_TYPES, 'DEFAULT_TYPES = "feat,fix,docs,perf"\n')
        write(latest, check.STANDARD_LABELS, (self.standards / check.STANDARD_LABELS).read_text())
        write(latest, check.SCHEDULE_TABLE, TABLE)
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertEqual(out.count('Waiting on a standards release'), 2, out)
        self.assertNotIn('drifted', out)

    def test_no_standards_checkout_fails(self) -> None:
        for path in sorted(self.standards.rglob('*'), reverse=True):
            path.rmdir() if path.is_dir() else path.unlink()
        self.standards.rmdir()
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('not checked out at .standards/', out)


if __name__ == '__main__':
    unittest.main()
