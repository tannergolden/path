#!/usr/bin/env python3
# fmt: off
# SPDX-FileCopyrightText: 2026 Tanner Golden
# SPDX-License-Identifier: MIT
"""Tests for the repository validator.

WHY THIS EXISTS. `validate-repository.py` runs as the `ci` job's
`lint-command` from the first commit, which makes it the only gate a fresh
repository actually has - and it had no test. It also enforced three rules
this repository contradicts elsewhere, so it failed files that
`.gitattributes` and `.editorconfig` require to look exactly that way.

Every test builds a throwaway repository, runs the real script as a
subprocess exactly as CI does, and asserts on its exit code and output.
Nothing here reads or writes the repository it ships in.

Run it:

    python3 .github/scripts/test_validate_repository.py
"""

from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / 'validate-repository.py'


class Repo:
    """A throwaway git repository with the validator installed."""

    def __init__(self) -> None:
        self.root = pathlib.Path(tempfile.mkdtemp(prefix='validate-test-'))
        self.run_git('init', '-q', '.')
        self.write('.github/scripts/validate-repository.py', SCRIPT.read_text(encoding='utf-8'))

    def run_git(self, *args: str) -> None:
        subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True)

    def write(self, rel: str, text: str, newline: str = '\n') -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.replace('\n', newline).encode('utf-8'))

    def run(self, event: dict | None = None) -> subprocess.CompletedProcess[str]:
        """Run the validator, under `event` as the payload of the run that started it.

        The suite runs inside CI, whose own event names this repository, so
        the variable is cleared unless a test hands over a payload of its own.
        """
        self.run_git('add', '-A')
        env = {k: v for k, v in os.environ.items() if k != 'GITHUB_EVENT_PATH'}
        if event is not None:
            payload = self.root.parent / f'{self.root.name}-event.json'
            payload.write_text(json.dumps(event), encoding='utf-8')
            env['GITHUB_EVENT_PATH'] = str(payload)
        return subprocess.run(
            [sys.executable, '.github/scripts/validate-repository.py'],
            cwd=self.root, capture_output=True, text=True, env=env,
        )

    def cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
        (self.root.parent / f'{self.root.name}-event.json').unlink(missing_ok=True)


class ValidatorTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)

    def assertClean(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(
            result.returncode, 0,
            f'expected a clean run, got exit {result.returncode}:\n'
            f'{result.stdout}\n{result.stderr}',
        )

    def assertFinding(
        self, result: subprocess.CompletedProcess[str], fragment: str
    ) -> None:
        self.assertEqual(
            result.returncode, 1,
            f'expected a finding, got exit {result.returncode}:\n'
            f'{result.stdout}\n{result.stderr}',
        )
        self.assertIn(fragment, result.stdout)


class TemplateRulesTestCase(ValidatorTestCase):
    """The rules this major added fail only in the template, so their tests run as the template."""

    INIT = 'This repository has not been initialised yet.\n'

    def setUp(self) -> None:
        super().setUp()
        self.repo.write('.github/TEMPLATE_INIT', self.INIT)


class TestLineEndings(ValidatorTestCase):
    """LF everywhere, except where .gitattributes forces CRLF."""

    def test_crlf_in_an_ordinary_file_is_reported(self) -> None:
        self.repo.write('notes.txt', 'a\nb\n', newline='\r\n')
        self.assertFinding(self.repo.run(), 'CRLF')

    def test_crlf_is_permitted_where_gitattributes_requires_it(self) -> None:
        # .gitattributes forces `eol=crlf` on these, so git checks them out
        # with CRLF on the runner. Failing them demands a file that cannot
        # exist: satisfying the linter violates .gitattributes, and vice versa.
        #
        # The exemption comes from the declaration, so the fixture has to make
        # it - a hardcoded suffix list would pass this test without the file
        # that gives the rule its authority.
        self.repo.write('.gitattributes', '*.bat text eol=crlf\n'
                                          '*.cmd text eol=crlf\n'
                                          '*.ps1 text eol=crlf\n')
        for name in ('build.bat', 'run.cmd', 'deploy.ps1'):
            self.repo.write(name, 'echo hello\n', newline='\r\n')
        self.assertClean(self.repo.run())

    def test_crlf_is_reported_where_gitattributes_does_not_ask_for_it(self) -> None:
        # The complement, and the reason the exemption is not a suffix list:
        # the same extension is a finding in a repository that never declared
        # it. The rule is what .gitattributes says, not what the name looks
        # like.
        self.repo.write('build.bat', 'echo hello\n', newline='\r\n')
        self.assertFinding(self.repo.run(), 'CRLF')

    def test_an_extension_nobody_anticipated_is_exempt_once_declared(self) -> None:
        self.repo.write('.gitattributes', '*.vbs text eol=crlf\n')
        self.repo.write('legacy.vbs', 'WScript.Echo "hi"\n', newline='\r\n')
        self.assertClean(self.repo.run())

    def test_crlf_is_still_reported_in_a_nested_windows_lookalike(self) -> None:
        self.repo.write('scripts/build.bat.md', 'a\nb\n', newline='\r\n')
        self.assertFinding(self.repo.run(), 'CRLF')

    def test_lf_in_a_windows_script_is_still_fine(self) -> None:
        self.repo.write('build.bat', 'echo hello\n')
        self.assertClean(self.repo.run())

    def test_a_windows_clone_that_stores_lf_passes(self) -> None:
        # core.autocrlf=true checks every file out with CRLF and stores it
        # with LF. Reading the working file reported every file in the
        # repository; what git stores is what a push carries.
        self.repo.run_git('config', 'core.autocrlf', 'true')
        self.repo.write('notes.txt', 'a\nb\n', newline='\r\n')
        self.repo.write('config.yml', 'key: value\n', newline='\r\n')
        self.assertClean(self.repo.run())

    def test_crlf_stored_mixed_with_lf_is_reported(self) -> None:
        self.repo.write('notes.txt', 'a\r\nb\n')
        self.assertFinding(self.repo.run(), 'notes.txt: CRLF')


class TestTrailingWhitespace(ValidatorTestCase):
    """Trailing spaces are noise - except in Markdown, where they are syntax."""

    def test_trailing_whitespace_is_reported(self) -> None:
        self.repo.write('config.yml', 'key: value   \n')
        self.assertFinding(self.repo.run(), 'trailing whitespace')

    def test_a_markdown_hard_line_break_is_permitted(self) -> None:
        # Two trailing spaces are Markdown's hard line break, and
        # .editorconfig sets `[*.md] trim_trailing_whitespace = false`
        # precisely so they survive.
        self.repo.write('NOTES.md', 'line one  \nline two\n')
        self.assertClean(self.repo.run())

    def test_markdown_is_still_checked_for_everything_else(self) -> None:
        self.repo.write('NOTES.md', 'no newline at the end')
        self.assertFinding(self.repo.run(), 'no newline at end of file')

    def test_a_patch_keeps_the_whitespace_it_carries(self) -> None:
        # An empty context line is a single space, and a patched line keeps
        # its own trailing spaces; trimmed, the patch no longer applies.
        patch = ('--- a/f.txt\n+++ b/f.txt\n@@ -1,3 +1,3 @@\n'
                 ' first  \n \n-old\n+new\n')
        self.repo.write('fix.patch', patch)
        self.repo.write('patches/fix.diff', patch)
        self.assertClean(self.repo.run())

    def test_r_markdown_and_quarto_keep_their_hard_breaks(self) -> None:
        # Two trailing spaces are a line break there, as in Markdown.
        self.repo.write('notes.Rmd', 'first line  \nsecond line\n')
        self.repo.write('report.qmd', 'first line  \nsecond line\n')
        self.assertClean(self.repo.run())

    def test_a_tsv_keeps_an_empty_last_field(self) -> None:
        # A trailing tab is an empty field, not stray whitespace.
        self.repo.write('lookup.tsv', 'key\tvalue\tnote\nalpha\t1\t\n')
        self.assertClean(self.repo.run())


class TestMdxHardBreaks(ValidatorTestCase):
    def test_an_mdx_hard_line_break_is_permitted(self) -> None:
        self.repo.write('docs/page.mdx', 'line one  \nline two\n')
        self.assertClean(self.repo.run())


class TestActionPins(ValidatorTestCase):
    """Every `uses:` must name a tag or a commit, never a branch."""

    def workflow(self, uses: str) -> str:
        return (
            'name: t\n'
            'on: push\n'
            'jobs:\n'
            '  a:\n'
            '    runs-on: ubuntu-latest\n'
            '    steps:\n'
            f'      - uses: {uses}\n'
        )

    def test_a_branch_ref_is_reported(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow('actions/checkout@main'))
        self.assertFinding(self.repo.run(), 'pinned to a branch')

    def test_a_missing_ref_is_reported(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow('actions/checkout'))
        self.assertFinding(self.repo.run(), 'has no ref')

    def test_a_tag_is_accepted(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow('actions/checkout@v4'))
        self.assertClean(self.repo.run())

    def test_a_quoted_tag_is_accepted(self) -> None:
        # Single-quoted scalars are this repository's dominant YAML style, and
        # the quotes are not part of the ref.
        self.repo.write('.github/workflows/t.yml', self.workflow("'actions/checkout@v4'"))
        self.assertClean(self.repo.run())

    def test_a_double_quoted_sha_is_accepted(self) -> None:
        sha = '3d3c42e5aac5ba805825da76410c181273ba90b1'
        self.repo.write('.github/workflows/t.yml', self.workflow(f'"actions/checkout@{sha}"'))
        self.assertClean(self.repo.run())

    def test_an_uppercase_sha_is_accepted(self) -> None:
        sha = '3D3C42E5AAC5BA805825DA76410C181273BA90B1'
        self.repo.write('.github/workflows/t.yml', self.workflow(f'actions/checkout@{sha}'))
        self.assertClean(self.repo.run())

    def test_a_quoted_branch_ref_is_still_reported(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow("'actions/checkout@main'"))
        self.assertFinding(self.repo.run(), 'pinned to a branch')

    def test_a_quoted_bare_ref_is_still_reported(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow("'actions/checkout'"))
        self.assertFinding(self.repo.run(), 'has no ref')

    def test_the_message_does_not_quote_the_quotes(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow("'actions/checkout@main'"))
        self.assertIn('`actions/checkout@main`', self.repo.run().stdout)

    def test_a_trailing_comment_is_not_part_of_the_ref(self) -> None:
        sha = '3d3c42e5aac5ba805825da76410c181273ba90b1'
        self.repo.write(
            '.github/workflows/t.yml', self.workflow(f'actions/checkout@{sha} # v7.0.1')
        )
        self.assertClean(self.repo.run())

    def test_a_local_action_needs_no_ref(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow('./.github/actions/thing'))
        self.assertClean(self.repo.run())


DEFAULT_BRANCH_GATE = '${{ github.ref_name == github.event.repository.default_branch }}'


class TestBranchFilters(TemplateRulesTestCase):
    """A trigger that lists its branches stops the day another branch becomes the default."""

    def workflow(self, trigger: str, job_if: str = DEFAULT_BRANCH_GATE, step_if: str = '') -> str:
        return (
            'name: t\n'
            'on:\n'
            f'{trigger}'
            'jobs:\n'
            '  a:\n'
            + (f"    if: {job_if}\n" if job_if else '')
            + '    runs-on: ubuntu-latest\n'
            '    steps:\n'
            '      - run: echo hi\n'
            + (f"        if: {step_if}\n" if step_if else '')
        )

    def test_a_push_list_beside_a_default_branch_gate_is_reported(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow('  push:\n    branches: [Development]\n'))
        self.assertFinding(self.repo.run(), 't.yml:4: the push trigger names its branches')

    def test_leaving_out_topic_branches_passes(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow("  push:\n    branches-ignore: ['*/**']\n"))
        self.assertClean(self.repo.run())

    def test_a_push_list_without_a_default_branch_gate_passes(self) -> None:
        # Preview Deploy's case: a promotion branch named on purpose, and
        # nothing that follows the default.
        self.repo.write('.github/workflows/t.yml', self.workflow("  push:\n    branches: ['Preview']\n", job_if=''))
        self.assertClean(self.repo.run())

    def test_a_list_matching_every_long_lived_branch_passes(self) -> None:
        for pattern in ("'*'", "'**'"):
            with self.subTest(pattern):
                self.repo.write('.github/workflows/t.yml',
                                self.workflow(f"  push:\n    branches: [{pattern}, 'release/**']\n"))
                self.assertClean(self.repo.run())

    def test_a_step_gated_on_the_default_branch_counts(self) -> None:
        self.repo.write('.github/workflows/t.yml', self.workflow(
            '  push:\n    branches:\n      - main\n', job_if='', step_if=DEFAULT_BRANCH_GATE))
        self.assertFinding(self.repo.run(), 'the push trigger names its branches')

    def test_the_alerts_workflow_run_list_is_reported(self) -> None:
        trigger = "  workflow_run:\n    workflows: ['🚦 Checks']\n    types: [completed]\n    branches: [Development]\n"
        self.repo.write('.github/workflows/ci-failure-alert.yml', self.workflow(trigger, job_if=''))
        self.assertFinding(self.repo.run(), 'ci-failure-alert.yml:6: the workflow_run trigger names its branches')

    def test_a_workflow_run_list_beside_a_default_branch_gate_is_reported(self) -> None:
        trigger = "  workflow_run:\n    workflows: ['🚦 Checks']\n    types: [completed]\n    branches: [Development]\n"
        self.repo.write('.github/workflows/t.yml', self.workflow(trigger))
        self.assertFinding(self.repo.run(), 't.yml:6: the workflow_run trigger names its branches')

    def test_a_projects_own_workflow_run_list_passes(self) -> None:
        # A deploy that follows CI on `main` names its branch on purpose.
        trigger = "  workflow_run:\n    workflows: ['CI']\n    types: [completed]\n    branches: [main]\n"
        self.repo.write('.github/workflows/deploy.yml', self.workflow(trigger, job_if=''))
        self.assertClean(self.repo.run())

    def test_a_workflow_run_leaving_out_topic_branches_passes(self) -> None:
        trigger = "  workflow_run:\n    workflows: ['🚦 Checks']\n    branches-ignore: ['*/**']\n"
        self.repo.write('.github/workflows/t.yml', self.workflow(trigger, job_if=''))
        self.assertClean(self.repo.run())

    def test_a_workflow_outside_github_workflows_is_not_one(self) -> None:
        self.repo.write('docs/examples/workflows/t.yml', self.workflow('  push:\n    branches: [main]\n'))
        self.assertClean(self.repo.run())


class TestScheduledWorkflowsWatched(TemplateRulesTestCase):
    """Nothing waits on a scheduled run, so 🚨 CI Failure Alerts must watch every one."""

    ALERTS = (
        "name: '🚨 CI Failure Alerts'\n"
        'on:\n'
        '  workflow_run:\n'
        '    workflows:\n'
        "      - '🚦 Checks'\n"
        '{extra}'
        '    types: [completed]\n'
        "    branches-ignore: ['*/**']\n"
        'jobs:\n'
        '  alert:\n'
        '    runs-on: ubuntu-latest\n'
        '    steps:\n'
        '      - run: echo alert\n'
    )
    NIGHTLY = (
        "name: '🌙 Nightly'\n"
        'on:\n'
        '  schedule:\n'
        "    - cron: '0 0 * * *'\n"
        '  workflow_dispatch:\n'
        'jobs:\n'
        '  a:\n'
        '    runs-on: ubuntu-latest\n'
        '    steps:\n'
        '      - run: echo hi\n'
    )

    def alerts(self, extra: str = '') -> None:
        self.repo.write('.github/workflows/ci-failure-alert.yml', self.ALERTS.format(extra=extra))

    def test_a_scheduled_workflow_left_off_the_list_is_reported(self) -> None:
        self.alerts()
        self.repo.write('.github/workflows/nightly.yml', self.NIGHTLY)
        self.assertFinding(self.repo.run(), 'nightly.yml:1: this workflow runs on a schedule, but '
                                            '.github/workflows/ci-failure-alert.yml does not watch `🌙 Nightly`')

    def test_a_watched_scheduled_workflow_passes(self) -> None:
        self.alerts("      - '🌙 Nightly'\n")
        self.repo.write('.github/workflows/nightly.yml', self.NIGHTLY)
        self.assertClean(self.repo.run())

    def test_a_workflow_with_no_schedule_need_not_be_watched(self) -> None:
        self.alerts()
        self.repo.write('.github/workflows/nightly.yml', self.NIGHTLY.replace(
            "  schedule:\n    - cron: '0 0 * * *'\n", ''))
        self.assertClean(self.repo.run())

    def test_without_the_alert_nothing_is_held_to_it(self) -> None:
        self.repo.write('.github/workflows/nightly.yml', self.NIGHTLY)
        self.assertClean(self.repo.run())

    def test_a_workflow_without_a_name_goes_by_its_path(self) -> None:
        self.alerts()
        self.repo.write('.github/workflows/nightly.yml', self.NIGHTLY.replace("name: '🌙 Nightly'\n", ''))
        self.assertFinding(self.repo.run(), 'does not watch `.github/workflows/nightly.yml`')


class TestParsing(ValidatorTestCase):
    """Every YAML and JSON file has to parse."""

    def test_invalid_yaml_is_reported(self) -> None:
        self.repo.write('config.yml', 'key: [unclosed\n')
        self.assertFinding(self.repo.run(), 'invalid YAML')

    def test_invalid_json_is_reported(self) -> None:
        self.repo.write('data.json', '{"a": 1,}\n')
        self.assertFinding(self.repo.run(), 'invalid JSON')

    def test_jsonc_comments_and_trailing_commas_are_accepted(self) -> None:
        self.repo.write(
            '.vscode/settings.json',
            '{\n  // a comment\n  "a": 1,\n  /* block */\n  "b": [1, 2,],\n}\n',
        )
        self.assertClean(self.repo.run())

    def test_an_unterminated_block_comment_is_reported_in_range(self) -> None:
        # The scan runs to end-of-input when the terminator is missing, then
        # used to append two more characters past the final newline - creating
        # a line that does not exist. GitHub silently drops an annotation whose
        # line is outside the file, so the finding vanished from the diff.
        self.repo.write('.vscode/settings.json', '{\n  /* never closed\n  "a": 1\n}\n')
        result = self.repo.run()
        self.assertEqual(result.returncode, 1)
        reported = [
            int(line.split('settings.json:')[1].split(':')[0])
            for line in result.stdout.splitlines()
            if 'settings.json:' in line and 'invalid' in line
        ]
        self.assertTrue(reported, f'no finding reported:\n{result.stdout}')
        for n in reported:
            self.assertLessEqual(n, 4, f'line {n} is past the end of a 4-line file')


class TestJsonc(ValidatorTestCase):
    """JSON with comments and trailing commas, where the tools that read it allow them."""

    # The shape `tsc --init` writes: comments everywhere, and a URL in a string.
    TSCONFIG = (
        '{\n'
        '  // Visit https://aka.ms/tsconfig to read more about this file\n'
        '  "$schema": "https://json.schemastore.org/tsconfig",\n'
        '  "compilerOptions": {\n'
        '    /* Language and Environment */\n'
        '    "target": "es2016",\n'
        '    "strict": true, /* Enable all strict type-checking options. */\n'
        '    "paths": {"@/*": ["./src/*",],},\n'
        '  },\n'
        '}\n'
    )

    def test_a_tsconfig_with_comments_and_trailing_commas_passes(self) -> None:
        for rel in ('tsconfig.json', 'apps/web/tsconfig.app.json', 'jsconfig.json'):
            self.repo.write(rel, self.TSCONFIG)
        self.assertClean(self.repo.run())

    def test_each_jsonc_name_passes(self) -> None:
        for rel in ('.devcontainer/python/devcontainer.json', '.devcontainer.json', '.vscode/x/tasks.json',
                    '.eslintrc.json', '.babelrc.json', 'turbo.json', 'deno.json', 'app.jsonc',
                    'api-extractor.json', 'tslint.json', '.oxlintrc.json',
                    'extension/language-configuration.json',
                    'web.code-workspace', '.vscode/go.code-snippets'):
            self.repo.write(rel, '{\n  // why\n  "a": [1, 2,],\n}\n')
        self.assertClean(self.repo.run())

    def test_a_byte_order_mark_is_not_a_json_error(self) -> None:
        self.repo.write('Properties/launchSettings.json', '\ufeff{\n  "profiles": {}\n}\n')
        self.repo.write('tsconfig.json', '\ufeff{\n  // why\n  "a": 1,\n}\n')
        self.assertClean(self.repo.run())

    def test_a_comment_in_strict_json_is_still_reported(self) -> None:
        self.repo.write('package.json', '{\n  // no\n  "name": "x"\n}\n')
        self.assertFinding(self.repo.run(), 'package.json:2: invalid JSON:')

    def test_a_file_marked_json_with_comments_is_parsed_as_jsonc(self) -> None:
        self.repo.write('nx.json', '{\n  // why\n  "a": 1,\n}\n')
        result = self.repo.run()
        self.assertFinding(result, 'linguist-language=JSON-with-Comments')
        self.repo.write('.gitattributes', 'nx.json linguist-language=JSON-with-Comments\n')
        self.assertClean(self.repo.run())

    def test_broken_jsonc_is_still_reported(self) -> None:
        self.repo.write('tsconfig.json', self.TSCONFIG.rstrip('}\n') + '\n')
        self.assertFinding(self.repo.run(), 'invalid JSONC')

    def test_a_suffix_that_means_jsonc_is_parsed_as_jsonc(self) -> None:
        self.repo.write('settings.jsonc', '{\n  "a": 1\n')
        self.assertFinding(self.repo.run(), 'settings.jsonc')

    def test_a_double_slash_in_a_string_is_not_a_comment(self) -> None:
        # Read as a comment, the rest of the line would vanish and leave the
        # string open.
        self.repo.write('.vscode/settings.json', '{"url": "https://example.com/a", "b": 1}\n')
        self.assertClean(self.repo.run())

    def test_a_comma_that_trails_nothing_is_still_reported(self) -> None:
        self.repo.write('.vscode/settings.json', '{,}\n')
        self.assertFinding(self.repo.run(), 'invalid JSONC')


class TestYamlTags(ValidatorTestCase):
    """A tag a tool defines for itself is data, and the YAML around it still has to parse."""

    def test_mkdocs_tags_pass(self) -> None:
        self.repo.write('mkdocs.yml', (
            'site_name: Docs\n'
            "site_url: !ENV [SITE_URL, 'http://localhost:8000/']\n"
            'markdown_extensions:\n'
            '  - pymdownx.emoji:\n'
            '      emoji_index: !!python/name:material.extensions.emoji.twemoji\n'
        ))
        self.assertClean(self.repo.run())

    def test_cloudformation_and_other_tags_pass(self) -> None:
        self.repo.write('template.yaml', (
            'Resources:\n'
            '  Fn:\n'
            '    Properties:\n'
            '      Role: !GetAtt Role.Arn\n'
            '      Bucket: !Ref Bucket\n'
            '      Name: !Sub "${AWS::StackName}-fn"\n'
            '      Size: !If [Big, 10, 1]\n'
            'handlers: !tagged_iterator { tag: app.handler }\n'
            'secret: !vault |\n'
            '  $ANSIBLE_VAULT;1.1;AES256\n'
        ))
        self.assertClean(self.repo.run())

    def test_broken_yaml_with_a_tag_is_still_reported(self) -> None:
        self.repo.write('template.yaml', 'Bucket: !Ref [unclosed\n')
        self.assertFinding(self.repo.run(), 'invalid YAML')


class TestTemplatedYaml(ValidatorTestCase):
    """YAML that a template engine renders is checked once rendered, not before."""

    # Go template syntax on a line that opens with a key, so neither `{%` nor a
    # line that opens with `{{` excuses it: only where it is can.
    HELM = 'metadata:\n  name: {{ .Release.Name }}-web\n'

    def test_a_helm_template_passes(self) -> None:
        self.repo.write('charts/web/Chart.yaml', 'apiVersion: v2\nname: web\nversion: 0.1.0\n')
        self.repo.write('charts/web/templates/deployment.yaml', self.HELM)
        self.repo.write('charts/web/templates/tests/test-connection.yaml', self.HELM)
        self.assertClean(self.repo.run())

    def test_a_templates_folder_outside_a_chart_is_still_yaml(self) -> None:
        self.repo.write('docs/templates/deployment.yaml', self.HELM)
        self.assertFinding(self.repo.run(), 'invalid YAML')

    def test_an_erb_config_passes(self) -> None:
        self.repo.write('config/database.yml', (
            'production:\n'
            '  primary:\n'
            '    database: app\n'
            '<% if ENV["REPLICA_URL"] %>\n'
            '  replica:\n'
            '    url: <%= ENV["REPLICA_URL"] %>\n'
            '<% end %>\n'))
        self.assertClean(self.repo.run())

    def test_a_chart_is_still_yaml_outside_its_templates(self) -> None:
        self.repo.write('charts/web/Chart.yaml', 'apiVersion: v2\nname: [web\n')
        self.assertFinding(self.repo.run(), 'Chart.yaml')

    def test_a_jinja_recipe_passes(self) -> None:
        self.repo.write('recipe/meta.yaml', (
            '{% set version = "1.0.0" %}\n'
            'package:\n'
            '  name: widget\n'
            '  version: {{ version }}\n'
        ))
        self.assertClean(self.repo.run())

    def test_a_line_opening_with_a_template_expression_passes(self) -> None:
        self.repo.write('deploy/values.yaml', 'image:\n{{ include "image" . }}\n  tag: x\n')
        self.assertClean(self.repo.run())

    def test_a_workflow_expression_is_no_excuse(self) -> None:
        # `${{ }}` sits inside a value, which parses, so a broken file
        # holding one is broken.
        self.repo.write('config.yml', 'run: echo ${{ github.sha }}\nkey: [unclosed\n')
        self.assertFinding(self.repo.run(), 'invalid YAML')


class TestCleanRepository(ValidatorTestCase):
    """The shape a fresh repository actually has."""

    def test_a_tidy_repository_passes(self) -> None:
        self.repo.write('README.md', '# Title\n')
        self.repo.write('config.yml', 'key: value\n')
        self.repo.write('data.json', '{"a": 1}\n')
        self.assertClean(self.repo.run())


# Built in halves for the reason the validator gives: initialisation, and
# Template Sync after it, rewrite the whole placeholder in this file too.
PLACEHOLDER = 'OWNER' + '/' + 'REPOSITORY'


class TestPlaceholders(ValidatorTestCase):
    """A placeholder is expected in the template and a defect after initialisation."""

    CONFIG = '.github/ISSUE_TEMPLATE/config.yml'
    LINK = (
        'blank_issues_enabled: false\n'
        'contact_links:\n'
        "  - name: Discussions\n"
        f"    url: 'https://github.com/{PLACEHOLDER}/discussions'\n"
        "    about: 'Questions.'\n"
    )

    def test_the_template_keeps_its_placeholders(self) -> None:
        self.repo.write('.github/TEMPLATE_INIT', 'Not initialised yet.\n')
        self.repo.write(self.CONFIG, self.LINK)
        self.repo.write('.github/CODEOWNERS', '* @your-org/your-team\n')
        self.assertClean(self.repo.run())

    def test_a_contact_link_left_on_the_placeholder_is_reported(self) -> None:
        self.repo.write(self.CONFIG, self.LINK)
        self.assertFinding(self.repo.run(), f'still names {PLACEHOLDER}')

    def test_a_replaced_contact_link_passes(self) -> None:
        self.repo.write(self.CONFIG, self.LINK.replace(PLACEHOLDER, 'octo/widget'))
        self.assertClean(self.repo.run())

    def test_a_comment_naming_the_placeholder_is_not_a_link(self) -> None:
        self.repo.write(self.CONFIG, f'# Replace {PLACEHOLDER} below.\nblank_issues_enabled: false\n')
        self.assertClean(self.repo.run())

    def test_a_codeowners_rule_naming_the_placeholder_team_is_reported(self) -> None:
        self.repo.write('.github/CODEOWNERS', '/docs/   @your-org/your-team\n')
        self.assertFinding(self.repo.run(), 'owns nothing')

    def test_a_commented_codeowners_rule_is_left_alone(self) -> None:
        self.repo.write('.github/CODEOWNERS', '# /docs/   @your-org/your-team\n* @octo\n')
        self.assertClean(self.repo.run())

    def test_initialisation_cannot_rewrite_the_check(self) -> None:
        """The defect: initialisation turned the placeholder in the validator
        into the repository's name, and the check failed every repository
        right after initialisation, on the link it had filled in."""
        here = pathlib.Path(__file__).resolve().parent
        for name in ('validate-repository.py', 'test_validate_repository.py'):
            self.assertNotIn(PLACEHOLDER, (here / name).read_text(encoding='utf-8'), name)

    def test_the_placeholder_elsewhere_is_not_this_checks_business(self) -> None:
        # A seed or a workflow comment may name it on purpose.
        self.repo.write('docs/guide.md', f'Run `gh attestation verify --repo {PLACEHOLDER}`.\n')
        self.assertClean(self.repo.run())


class TestBinaryFiles(ValidatorTestCase):
    """What counts as binary is .gitattributes' answer, not a suffix list."""

    def test_a_file_gitattributes_calls_binary_is_not_read_as_text(self) -> None:
        # The bug this replaces: the suffix list covered 14 extensions where
        # .gitattributes marked about forty, so committing a logo in one of
        # the other twenty-six failed the run with "not valid UTF-8".
        self.repo.write('.gitattributes', '*.avif binary\n')
        (self.repo.root / 'logo.avif').write_bytes(b'\x00\x01\xff\xfe not utf-8')
        self.assertClean(self.repo.run())

    def test_an_undeclared_binary_is_still_skipped_by_the_nul_heuristic(self) -> None:
        # No declaration at all: git falls back to looking for a NUL byte
        # under `text=auto`, and so does this.
        (self.repo.root / 'mystery.qqq').write_bytes(b'\x00\x01\xff\xfe')
        self.assertClean(self.repo.run())

    def test_a_text_file_that_is_not_utf8_is_still_reported(self) -> None:
        # No NUL bytes and no binary declaration, so it is a text file this
        # repository cannot read - which is a real finding, not an exemption.
        (self.repo.root / 'latin1.txt').write_bytes('caf\xe9\n'.encode('latin-1'))
        self.assertFinding(self.repo.run(), 'not valid UTF-8')


class TestCompiledCode(ValidatorTestCase):
    """Nobody can review a binary, so none is committed (OpenSSF OSPS-QA-05)."""

    def commit(self, rel: str, data: bytes) -> subprocess.CompletedProcess[str]:
        path = self.repo.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return self.repo.run()

    def test_an_elf_binary_is_reported_whatever_it_is_called(self) -> None:
        self.assertFinding(self.commit('tools/helper.dat', b'\x7fELF\x02\x01\x01' + b'\0' * 64), 'an ELF executable')

    def test_a_mach_o_binary_is_reported(self) -> None:
        self.assertFinding(self.commit('bin/tool', b'\xcf\xfa\xed\xfe' + b'\0' * 64), 'a Mach-O')

    def test_a_windows_binary_is_reported(self) -> None:
        header = bytearray(b'MZ' + b'\0' * 0x7E)
        header[0x3C:0x40] = (0x40).to_bytes(4, 'little')
        header[0x40:0x44] = b'PE\0\0'
        self.assertFinding(self.commit('setup.bin', bytes(header)), 'a Windows executable')

    def test_text_that_happens_to_start_with_mz_is_not(self) -> None:
        self.repo.write('notes/MZ.txt', 'MZ is where the notes start, and that is all.\n' * 3)
        self.assertClean(self.repo.run())

    def test_a_java_class_is_reported(self) -> None:
        self.assertFinding(self.commit('out/App.class', b'\xca\xfe\xba\xbe\x00\x00\x00\x41'), 'compiled Java class')

    def test_python_bytecode_is_reported_by_suffix(self) -> None:
        self.assertFinding(self.commit('pkg/mod.pyc', b'\x6f\x0d\x0d\x0a' + b'\0' * 12), 'a .pyc file')

    def test_a_jar_is_reported(self) -> None:
        self.assertFinding(self.commit('libs/thing.jar', b'PK\x03\x04' + b'\0' * 26), 'a .jar file')

    def test_an_empty_fixture_with_a_binary_suffix_passes(self) -> None:
        self.assertClean(self.commit('vendor/vcpkg/test-data/lib/foo.dll', b''))

    def test_a_file_git_lfs_stores_passes_once_fetched(self) -> None:
        self.repo.write('.gitattributes', '*.dll filter=lfs diff=lfs merge=lfs -text\n')
        self.assertClean(self.commit('Assets/Plugins/steam_api64.dll', b'MZ' + b'\0' * 62))

    def test_a_beam_file_warns_until_the_next_major(self) -> None:
        result = self.commit('ebin/Elixir.Widget.beam', b'FOR1\0\0\0\x10BEAMAtU8')
        self.assertClean(result)
        self.assertIn('a .beam file is committed', result.stdout)
        self.assertIn(TestNewRulesWarnInAGeneratedRepository.WARNED, result.stdout)

    def test_the_build_tools_wrapper_jars_pass(self) -> None:
        for rel in ('gradle/wrapper/gradle-wrapper.jar',
                    'android/gradle/wrapper/gradle-wrapper.jar',
                    '.mvn/wrapper/maven-wrapper.jar'):
            (self.repo.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.repo.root / rel).write_bytes(b'PK\x03\x04' + b'\0' * 26)
        self.assertClean(self.repo.run())

    def test_a_binary_marked_reviewed_passes(self) -> None:
        self.repo.write('.gitattributes', 'tests/fixtures/*.elf binary reviewed-binary\n')
        self.assertClean(self.commit('tests/fixtures/hello.elf', b'\x7fELF\x02\x01\x01' + b'\0' * 64))

    def test_an_image_is_not_compiled_code(self) -> None:
        self.repo.write('.gitattributes', '*.png binary\n')
        self.assertClean(self.commit('assets/logo.png', b'\x89PNG\r\n\x1a\n' + b'\0' * 32))

    LFS_POINTER = (b'version https://git-lfs.github.com/spec/v1\n'
                   b'oid sha256:4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393\n'
                   b'size 12345\n')

    def test_a_git_lfs_pointer_is_not_the_binary_it_stands_for(self) -> None:
        # A checkout without LFS holds the pointer, three lines of text,
        # under the binary's own name.
        self.assertClean(self.commit('libs/thing.jar', self.LFS_POINTER))

    def test_a_binary_opening_like_a_pointer_is_still_reported(self) -> None:
        # A jar is a zip, read from its end, so it still loads with text in
        # front of it: the first line alone proves nothing.
        jar = b'version https://git-lfs.github.com/spec/v1\n' + b'PK\x03\x04' + b'\0' * 26
        self.assertFinding(self.commit('libs/thing.jar', jar), 'a .jar file')


class TestPublicRepository(ValidatorTestCase):
    """A public repository keeps no vulnerability issue form: an issue there is public."""

    FORM = '.github/ISSUE_TEMPLATE/Vulnerability-Report.yaml'
    PUBLIC = {'repository': {'full_name': 'octo/widget', 'private': False, 'visibility': 'public'}}
    PRIVATE = {'repository': {'full_name': 'octo/widget', 'private': True, 'visibility': 'private'}}

    def setUp(self) -> None:
        super().setUp()
        self.repo.write(self.FORM, "name: 'Vulnerability Report'\ndescription: 'Private repositories only.'\n")

    def test_a_public_repository_keeping_the_form_is_reported(self) -> None:
        self.assertFinding(self.repo.run(self.PUBLIC), 'published the moment it is filed')

    def test_an_event_naming_only_the_private_flag_is_read_too(self) -> None:
        self.assertFinding(self.repo.run({'repository': {'private': False}}), 'delete the form')

    def test_a_private_repository_keeps_it(self) -> None:
        self.assertClean(self.repo.run(self.PRIVATE))

    def test_the_template_keeps_it_for_the_private_repositories_it_generates(self) -> None:
        self.repo.write('.github/TEMPLATE_INIT', 'Not initialised yet.\n')
        self.assertClean(self.repo.run(self.PUBLIC))

    def test_a_public_repository_without_the_form_passes(self) -> None:
        (self.repo.root / self.FORM).unlink()
        self.assertClean(self.repo.run(self.PUBLIC))

    def test_a_run_that_cannot_tell_checks_nothing(self) -> None:
        for event in (None, {'schedule': '0 3 * * 1'}, {'repository': 'octo/widget'}):
            self.assertClean(self.repo.run(event))

    def test_an_unreadable_event_is_not_a_crash(self) -> None:
        self.repo.run_git('add', '-A')
        env = dict(os.environ, GITHUB_EVENT_PATH=str(self.repo.root / 'missing.json'))
        result = subprocess.run([sys.executable, '.github/scripts/validate-repository.py'],
                                cwd=self.repo.root, capture_output=True, text=True, env=env)
        self.assertClean(result)


# The owner's half of docs/Prompts.md exactly as the template ships it, from
# the comment that closes the Golden Path prompts to the end. It is copied here
# rather than read from the page, so an owner writing prompts of their own
# never turns these tests red; a deliberate change to that half updates both.
OWNER_HALF = '''<!-- The Golden Path prompts end here. Everything below this comment is this repository's own, and no template writes to it. -->

---

## ✍️ This Repository's Prompts

> [!TIP]
> **Write this repository's own prompts here**: prompts that only make sense in
> it, such as ones for using it, changing it or understanding how it works. Give
> each a `###` heading, a **Use when** line, a **Fill in** line if it has
> placeholders, and the prompt in one `text` block. If you have many, group them
> under `##` sections of your own after this one. Nothing upstream ever writes
> here. Prompts that work in any repository, and how to write a good one, are in
> the [universal prompts](https://github.com/tannergolden/intelligence/blob/Development/docs/Prompts.md).

---

<div align="center">

**The template's prompts above. Yours below.**

[↑ Back to Top](#top)

<br />

Built with ❤️ by the Engineering Team. Distributed under the terms in [LICENSE](/LICENSE).

</div>
'''
GOLDEN_PATH_HALF = '''# Prompts

<!-- The Golden Path prompts start here. Write nothing inside. -->

### Fit My Project Into This Scaffold

**Use when** you have just generated a repository.

'''


class TestPromptsPage(ValidatorTestCase):
    """The owner's half of docs/Prompts.md, held still in the template alone."""

    def setUp(self) -> None:
        super().setUp()
        self.page = GOLDEN_PATH_HALF + OWNER_HALF
        self.repo.write('.github/TEMPLATE_INIT', 'This repository has not been initialised yet.\n')

    def test_the_page_as_shipped_passes(self) -> None:
        self.repo.write('docs/Prompts.md', self.page)
        self.assertClean(self.repo.run())

    def test_a_change_to_the_golden_path_prompts_passes(self) -> None:
        self.repo.write('docs/Prompts.md', self.page.replace(
            '### Fit My Project Into This Scaffold', '### Fit My Project Into This Layout'))
        self.assertClean(self.repo.run())

    def test_a_change_to_the_owners_section_is_reported(self) -> None:
        self.repo.write('docs/Prompts.md', self.page.replace(
            "Write this repository's own prompts here", 'Write your own prompts here'))
        self.assertFinding(self.repo.run(), "the owner's section changed")

    def test_a_missing_closing_comment_is_reported(self) -> None:
        self.repo.write('docs/Prompts.md', self.page.replace(
            '<!-- The Golden Path prompts end here.', '<!-- The prompts end here.'))
        self.assertFinding(self.repo.run(), 'one opening and one closing comment')

    def test_an_owner_writing_prompts_after_initialisation_passes(self) -> None:
        self.repo.write('docs/Prompts.md', self.page.replace(
            "Write this repository's own prompts here", 'Write our own prompts here'))
        (self.repo.root / '.github' / 'TEMPLATE_INIT').unlink()
        self.assertClean(self.repo.run())


class TestFooterLicence(ValidatorTestCase):
    """A footer links its licence from the repository root, and names none."""

    # The footer as every page here closes: after the last `---`, a centered
    # block, and nothing after it.
    FOOTER = '---\n\n<div align="center">\n\n**Closing line.**\n\nBuilt with care. {clause}\n\n</div>\n'
    PAGE = '# Page\n\nBody.\n\n' + FOOTER
    CLAUSE = 'Distributed under the terms in [LICENSE](/LICENSE).'

    def page(self, clause: str, rel: str = 'docs/Page.md') -> None:
        self.repo.write(rel, self.PAGE.format(clause=clause))

    def test_the_root_link_passes(self) -> None:
        self.page(self.CLAUSE)
        self.assertClean(self.repo.run())

    def test_a_named_licence_is_reported(self) -> None:
        self.page('Distributed under the MIT License.')
        self.assertFinding(self.repo.run(), 'the footer names its licence, MIT')

    def test_a_named_licence_beside_the_link_is_reported(self) -> None:
        self.page('Distributed under the Apache License 2.0, in [LICENSE](/LICENSE).')
        self.assertFinding(self.repo.run(), 'the footer names its licence, Apache')

    def test_a_relative_link_is_reported(self) -> None:
        """It resolves where it is, and breaks when the page is copied to another depth."""
        self.page('Distributed under the terms in [LICENSE](../LICENSE).')
        self.assertFinding(self.repo.run(), 'does not link its licence from the repository root')

    def test_a_footer_with_no_link_is_reported(self) -> None:
        self.page("Distributed under the terms in this repository's LICENSE.")
        self.assertFinding(self.repo.run(), 'does not link its licence from the repository root')

    def test_another_name_for_the_licence_file_passes(self) -> None:
        self.page('Distributed under the terms in [COPYING](/COPYING).')
        self.assertClean(self.repo.run())

    def test_a_clause_quoted_as_code_is_not_a_footer(self) -> None:
        self.repo.write('docs/Guide.md', '# Guide\n\n' + self.FOOTER.replace('Built with care. {clause}', (
            'Never write `Distributed under the MIT License.` in a footer.\n\n'
            '```markdown\nDistributed under the MIT License.\n```\n\n'
            f'{self.CLAUSE}'
        )))
        self.assertClean(self.repo.run())

    def test_the_body_is_not_the_footer(self) -> None:
        """The defect: a README saying in its body what licence it is under failed."""
        self.repo.write('README.md', (
            '# Widget\n\n## License\n\nDistributed under the MIT License. See LICENSE.\n\n'
            + self.FOOTER.format(clause=self.CLAUSE)
        ))
        self.assertClean(self.repo.run())

    def test_a_page_without_a_footer_is_not_held_to_one(self) -> None:
        self.repo.write('README.md', '# Widget\n\n---\n\nDistributed under the MIT License.\n')
        self.assertClean(self.repo.run())

    def test_a_centered_block_the_page_goes_on_after_is_not_the_footer(self) -> None:
        self.repo.write('README.md', (
            '# Widget\n\n---\n\n<p align="center"><img src="logo.svg" alt="Logo"></p>\n\n'
            'Distributed under the MIT License.\n'
        ))
        self.assertClean(self.repo.run())

    def test_the_footer_is_the_last_centered_block(self) -> None:
        # Other centered blocks may come between the last `---` and the
        # footer, as the trophies do in this repository's README, and a
        # comment may close the page after it.
        self.repo.write('README.md', (
            '# Widget\n\n---\n\n<p align="center">\n  <img src="a.svg" alt="A">\n</p>\n\n'
            '<div align="center">\n\nDistributed under the MIT License.\n\n</div>\n<!-- footer:end -->\n'
        ))
        self.assertFinding(self.repo.run(), 'README.md:11: the footer names its licence, MIT')

    def test_only_markdown_is_read(self) -> None:
        self.repo.write('NOTICE.txt', 'Distributed under the MIT License.\n')
        self.assertClean(self.repo.run())

    def test_the_template_is_held_to_it_as_well(self) -> None:
        """Unlike a placeholder, a stale footer is a defect before initialisation too."""
        self.repo.write('.github/TEMPLATE_INIT', 'This repository has not been initialised yet.\n')
        self.page('Distributed under the MIT License.', 'docs/templates/Seed.md')
        self.assertFinding(self.repo.run(), 'the footer names its licence')


class TestNewRulesWarnInAGeneratedRepository(ValidatorTestCase):
    """The rules this major added warn a generated repository, which receives them by sync, and fail nothing there."""

    WARNED = 'A warning in this major; from the next, a failure'

    def assertWarned(self, result: subprocess.CompletedProcess[str], fragment: str) -> None:
        self.assertClean(result)
        self.assertIn(fragment, result.stdout)
        self.assertIn(self.WARNED, result.stdout)

    def test_code_without_a_test_warns(self) -> None:
        self.repo.write('src/app.py', 'print(1)\n')
        self.assertWarned(self.repo.run(), 'no test of its own was found')

    def test_an_unwatched_schedule_warns(self) -> None:
        self.repo.write('.github/workflows/ci-failure-alert.yml',
                        TestScheduledWorkflowsWatched.ALERTS.format(extra=''))
        self.repo.write('.github/workflows/nightly.yml', TestScheduledWorkflowsWatched.NIGHTLY)
        self.assertWarned(self.repo.run(), 'does not watch `🌙 Nightly`')

    def test_a_composite_action_pinned_to_a_branch_warns(self) -> None:
        self.repo.write('.github/actions/setup-thing/action.yml', (
            "name: 'Setup'\n"
            'runs:\n'
            "  using: 'composite'\n"
            '  steps:\n'
            '    - uses: actions/cache@main\n'))
        self.assertWarned(self.repo.run(), 'action.yml:5: `actions/cache@main` is pinned to a branch')

    def test_a_schedule_compared_with_no_cron_of_its_own_warns(self) -> None:
        self.repo.write('.github/workflows/ci-failure-alert.yml',
                        TestScheduledWorkflowsWatched.ALERTS.format(extra=''))
        self.repo.write('.github/workflows/m.yml', (
            "name: 'M'\n"
            'on:\n'
            '  schedule:\n'
            "    - cron: '17 6 * * 2' # weekly\n"
            'jobs:\n'
            '  prune:\n'
            "    if: ${{ github.event.schedule == '0 6 * * 1' }}\n"
            "    runs-on: 'ubuntu-latest'\n"
            '    steps:\n'
            "      - run: 'true'\n"))
        self.assertWarned(self.repo.run(), "m.yml:7: `0 6 * * 1` is compared with the schedule")

    def test_a_schedule_compared_with_its_own_cron_says_nothing(self) -> None:
        self.repo.write('.github/workflows/m.yml', (
            "name: 'M'\n"
            'on:\n'
            '  schedule:\n'
            '    - cron: 0 6 * * 1\n'
            'jobs:\n'
            '  prune:\n'
            "    if: github.event.schedule == '0 6 * * 1'\n"
            "    runs-on: 'ubuntu-latest'\n"
            '    steps:\n'
            "      - run: 'true'\n"))
        self.assertNotIn('is compared with the schedule', self.repo.run().stdout)

    def test_a_push_list_beside_a_default_branch_gate_warns(self) -> None:
        workflow = TestBranchFilters.workflow(None, '  push:\n    branches: [Development]\n')
        self.repo.write('.github/workflows/t.yml', workflow)
        self.assertWarned(self.repo.run(), 't.yml:4: the push trigger names its branches')

    def test_the_template_still_fails_on_them(self) -> None:
        self.repo.write('.github/TEMPLATE_INIT', TemplateRulesTestCase.INIT)
        self.repo.write('src/app.py', 'print(1)\n')
        result = self.repo.run()
        self.assertFinding(result, 'no test of its own was found')
        self.assertNotIn(self.WARNED, result.stdout)


class TestFilesNobodyWritesByHand(ValidatorTestCase):
    """Vendored code, a tool's output, fixtures and data keep the bytes they arrived with."""

    UNTIDY = 'value   \nno final newline'

    def test_a_vendored_file_is_not_held_to_the_layout_rules(self) -> None:
        self.repo.write('.gitattributes', 'vendor/** linguist-vendored=true\n')
        self.repo.write('vendor/lib/a.go', self.UNTIDY)
        self.repo.write('vendor/lib/broken.json', '{')
        self.assertClean(self.repo.run())

    def test_a_generated_file_is_not_held_to_the_layout_rules(self) -> None:
        self.repo.write('.gitattributes', '/dist/** linguist-generated=true\n')
        self.repo.write('dist/index.js', self.UNTIDY)
        self.assertClean(self.repo.run())

    def test_a_fixture_or_snapshot_folder_keeps_its_bytes(self) -> None:
        self.repo.write('tests/fixtures/invalid.json', '{\n')
        self.repo.write('internal/testdata/padded.txt', self.UNTIDY)
        self.repo.write('src/__snapshots__/view.test.ts.snap', self.UNTIDY)
        self.repo.write('tests/test_x.py', 'pass\n')
        self.assertClean(self.repo.run())

    def test_a_drawing_snapshot_or_source_map_keeps_its_layout(self) -> None:
        self.repo.write('public/logo.svg', '<svg/>')
        self.repo.write('view.snap', self.UNTIDY)
        self.repo.write('bundle.js.map', '{"version":3}')
        self.assertClean(self.repo.run())

    def test_a_file_marked_minus_whitespace_skips_the_layout_rules_only(self) -> None:
        self.repo.write('.gitattributes', 'DESCRIPTION -whitespace\nbad.json -whitespace\n')
        self.repo.write('DESCRIPTION', self.UNTIDY)
        self.repo.write('bad.json', '{\n')
        result = self.repo.run()
        self.assertFinding(result, 'bad.json:1: invalid JSON')
        self.assertNotIn('DESCRIPTION', result.stdout)

    def test_data_marked_minus_text_is_binary(self) -> None:
        self.repo.write('.gitattributes', 'data/** -text\n')
        self.repo.write('data/raw/events.json', '{"a": 1}\n{"a": 2}\n')
        self.repo.write('data/raw/latin1.csv', 'x')
        (self.repo.root / 'data/raw/latin1.csv').write_bytes(b'caf\xe9\n')
        self.assertClean(self.repo.run())

    def test_a_hand_written_file_is_still_held_and_the_way_out_is_named(self) -> None:
        self.repo.write('notes.txt', self.UNTIDY)
        result = self.repo.run()
        self.assertFinding(result, 'notes.txt:1: trailing whitespace')
        self.assertIn('linguist-vendored=true', result.stdout)
        self.assertIn('`-text`', result.stdout)

    def test_a_placeholder_alone_does_not_name_the_way_out(self) -> None:
        self.repo.write('.github/CODEOWNERS', '* @your-org/your-team\n')
        result = self.repo.run()
        self.assertFinding(result, 'CODEOWNERS')
        self.assertNotIn('linguist-vendored=true', result.stdout)


class TestYamlValues(ValidatorTestCase):
    """Whether a file is YAML is a question of syntax: a value YAML allows never crashes the run."""

    def test_values_python_cannot_build_are_still_yaml(self) -> None:
        for value in ('0000-00-00', '2026-13-45', '2026-01-01 25:00:00', '0x_', '!!int abc', '!!bool maybe'):
            with self.subTest(value):
                self.repo.write('db/seeds.yml', f'deleted_at: {value}\n')
                result = self.repo.run()
                self.assertClean(result)
                self.assertNotIn('Traceback', result.stderr)

    def test_a_complex_key_is_yaml(self) -> None:
        self.repo.write('map.yml', '? [a, b]\n: 1\n')
        self.assertClean(self.repo.run())

    def test_a_syntax_error_is_still_reported_beside_the_others(self) -> None:
        self.repo.write('db/seeds.yml', 'deleted_at: 0000-00-00\n')
        self.repo.write('broken.yml', 'key: [unclosed\n')
        self.repo.write('notes.txt', 'tail   \n')
        result = self.repo.run()
        self.assertFinding(result, 'broken.yml')
        self.assertIn('notes.txt:1: trailing whitespace', result.stdout)

    def test_a_dependabot_value_python_cannot_build_does_not_crash(self) -> None:
        self.repo.write('.github/dependabot.yml', 'version: 2\nupdated: 0000-00-00\nupdates: []\n')
        self.repo.write('package.json', '{}\n')
        result = self.repo.run()
        self.assertClean(result)
        self.assertNotIn('Traceback', result.stderr)


class TestOwnTests(TemplateRulesTestCase):
    """Once a code folder holds code, the project needs a test of its own, wherever its ecosystem keeps tests."""

    FINDING = 'no test of its own was found'

    def layout(self, files: dict[str, str]) -> subprocess.CompletedProcess[str]:
        """Run a repository of its own for one layout, so the layouts in a test never mix."""
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.write('.github/TEMPLATE_INIT', self.INIT)
        for rel, text in files.items():
            repo.write(rel, text)
        return repo.run()

    def test_the_template_layout_needs_no_tests(self) -> None:
        for rel in ('src/README.md', 'src/app/README.md', 'packages/README.md', 'tests/README.md'):
            self.repo.write(rel, '# Folder\n')
        self.assertClean(self.repo.run())

    def test_code_without_a_test_is_reported(self) -> None:
        self.repo.write('src/app/main.py', 'print("hi")\n')
        self.assertFinding(self.repo.run(), self.FINDING)

    def test_code_in_packages_counts_too(self) -> None:
        self.repo.write('packages/calc/index.js', 'module.exports = 1;\n')
        self.assertFinding(self.repo.run(), self.FINDING)

    def test_a_test_under_tests_passes(self) -> None:
        self.repo.write('src/app/main.py', 'print("hi")\n')
        self.repo.write('tests/unit/test_main.py', 'import unittest\n')
        self.assertClean(self.repo.run())

    def test_readmes_and_placeholders_in_tests_are_not_tests(self) -> None:
        self.repo.write('src/app/main.py', 'print("hi")\n')
        self.repo.write('tests/README.md', '# Tests\n')
        self.repo.write('tests/unit/.gitkeep', '')
        self.assertFinding(self.repo.run(), self.FINDING)

    def test_a_go_test_beside_the_code_passes(self) -> None:
        self.repo.write('packages/calc/calc.go', 'package calc\n')
        self.repo.write('packages/calc/calc_test.go', 'package calc\n')
        self.assertClean(self.repo.run())

    def test_a_file_in_a_test_folder_beside_the_code_passes(self) -> None:
        self.repo.write('src/main/java/App.java', 'class App {}\n')
        self.repo.write('src/test/java/Fixtures.java', 'class Fixtures {}\n')
        self.assertClean(self.repo.run())

    def test_names_that_only_contain_test_are_code(self) -> None:
        self.repo.write('src/latest.py', 'x = 1\n')
        self.repo.write('src/contest/inspect.py', 'x = 1\n')
        self.assertFinding(self.repo.run(), self.FINDING)

    def test_dotfiles_are_neither_code_nor_tests(self) -> None:
        self.repo.write('src/.gitkeep', '')
        self.repo.write('src/app/.eslintrc.json', '{}\n')
        self.assertClean(self.repo.run())

    def test_the_finding_names_the_first_file_of_code(self) -> None:
        self.repo.write('src/b.py', 'x = 1\n')
        self.repo.write('src/a.py', 'x = 1\n')
        self.assertFinding(self.repo.run(), 'src/a.py: src/ holds code')

    def test_each_ecosystems_own_test_layout_passes(self) -> None:
        layouts = {
            'Node test/': {'src/index.js': 'x\n', 'test/index.js': 'x\n'},
            'Jest __tests__/': {'src/App.js': 'x\n', '__tests__/App.js': 'x\n'},
            'Crystal spec/': {'src/widget.cr': 'x\n', 'spec/widget_spec.cr': 'x\n'},
            'RSpec spec/': {'lib/widget.rb': 'x\n', 'spec/widget_spec.rb': 'x\n'},
            'Perl t/': {'lib/Widget.pm': '1;\n', 't/basic.t': 'ok\n'},
            'Elixir test/': {'lib/widget.ex': 'x\n', 'test/widget_test.exs': 'x\n'},
            'Dart test/': {'lib/main.dart': 'x\n', 'test/widget_test.dart': 'x\n'},
            'Swift Tests/': {'src/App.swift': 'x\n', 'Tests/AppTests/AppTests.swift': 'x\n'},
            'Go beside the code': {'cmd/app/main.go': 'x\n', 'internal/calc/calc.go': 'x\n',
                                   'internal/calc/calc_test.go': 'x\n'},
            'Rust tests/': {'crates/core/src/lib.rs': 'x\n', 'crates/core/tests/api.rs': 'x\n'},
            'Angular spec': {'src/app/app.ts': 'x\n', 'src/app/app.spec.ts': 'x\n'},
            '.NET test project': {'src/Widget/Widget.cs': 'x\n', 'test/Widget.Tests/Parsing.cs': 'x\n'},
        }
        for name, files in layouts.items():
            with self.subTest(name):
                self.assertClean(self.layout(files))

    def test_a_rust_unit_test_inside_the_code_passes(self) -> None:
        self.repo.write('src/lib.rs', (
            'pub fn add(a: u64, b: u64) -> u64 {\n    a + b\n}\n\n'
            '#[cfg(test)]\nmod tests {\n    use super::*;\n\n    #[test]\n'
            '    fn it_works() {\n        assert_eq!(add(2, 2), 4);\n    }\n}\n'
        ))
        self.assertClean(self.repo.run())

    def test_rust_code_without_a_test_is_reported(self) -> None:
        self.repo.write('src/main.rs', 'fn main() {\n    println!("Hello, world!");\n}\n')
        self.assertFinding(self.repo.run(), self.FINDING)

    def test_a_zig_test_block_inside_the_code_passes(self) -> None:
        self.repo.write('src/main.zig', (
            'const std = @import("std");\n\npub fn main() void {}\n\n'
            'test "simple test" {\n    try std.testing.expect(true);\n}\n'
        ))
        self.assertClean(self.repo.run())

    def test_jvm_packages_named_like_examples_are_still_code(self) -> None:
        self.assertFinding(self.layout({'src/main/java/com/example/demo/App.java': 'class App {}\n'}),
                           self.FINDING)
        self.assertClean(self.layout({
            'src/main/java/com/example/demo/App.java': 'class App {}\n',
            'src/test/java/com/example/demo/AppTests.java': 'class AppTests {}\n',
        }))
        self.assertFinding(self.layout({'src/main/scala/example/Hello.scala': 'object Hello\n'}), self.FINDING)

    def test_swiftpm_sources_and_a_modules_src_are_code(self) -> None:
        self.assertFinding(self.layout({'Sources/Kit/Kit.swift': 'public struct Kit {}\n'}), self.FINDING)
        self.assertFinding(self.layout({'app/src/main/java/com/acme/Main.kt': 'fun main() {}\n'}), self.FINDING)
        self.assertClean(self.layout({'Sources/Kit/Kit.swift': 'public struct Kit {}\n',
                                      'Tests/KitTests/KitTests.swift': 'final class KitTests {}\n'}))

    def test_each_conventional_code_folder_counts(self) -> None:
        for rel in ('lib/widget.rb', 'cmd/app/main.go', 'internal/calc/calc.go', 'pkg/calc/calc.go',
                    'crates/core/src/lib.rs'):
            with self.subTest(rel):
                self.assertFinding(self.layout({rel: 'x\n'}), f'{rel.split("/")[0]}/ holds code')

    def test_a_folder_gitattributes_marks_as_pages_is_not_code(self) -> None:
        """A docs site's src/ holds its pages; the owner says so the way GitHub's language statistics read it."""
        for marking in ('linguist-documentation', 'linguist-generated', 'linguist-vendored=true'):
            with self.subTest(marking):
                self.assertClean(self.layout({'.gitattributes': f'/src/** {marking}\n',
                                              'src/pages/index.js': 'x\n', 'src/css/custom.css': 'x\n'}))
        # Switched off, or marking another folder, it holds the code to the rule as before.
        self.assertFinding(self.layout({'.gitattributes': '/src/** -linguist-documentation\n',
                                        'src/pages/index.js': 'x\n'}), self.FINDING)
        self.assertFinding(self.layout({'.gitattributes': '/website/** linguist-documentation\n',
                                        'src/pages/index.js': 'x\n'}), self.FINDING)

    def test_the_finding_says_where_tests_may_live(self) -> None:
        self.repo.write('lib/tasks/widget.rake', 'task :widget\n')
        result = self.repo.run()
        for place in ('spec/', 'foo_test.go', 'test_foo.py', 'linguist-documentation'):
            self.assertIn(place, result.stdout + result.stderr)

    def test_docs_examples_benchmarks_assets_and_vendored_code_are_not_code(self) -> None:
        for rel in ('packages/widget/examples/demo.js', 'src/docs/conf.py', 'crates/core/benches/speed.rs',
                    'src/assets/logo.svg', 'pkg/vendor/dep/dep.go', 'packages/widget/node_modules/dep/index.js'):
            self.repo.write(rel, 'x\n')
        self.assertClean(self.repo.run())

    def test_the_templates_own_tests_are_not_the_projects(self) -> None:
        self.repo.write('src/app.py', 'x = 1\n')
        self.repo.write('.github/scripts/test_tool.py', 'import unittest\n')
        self.assertFinding(self.repo.run(), self.FINDING)

    def test_a_vendored_or_example_test_is_not_the_projects(self) -> None:
        self.repo.write('src/app.go', 'package app\n')
        self.repo.write('vendor/dep/dep_test.go', 'package dep\n')
        self.repo.write('examples/demo/demo_test.go', 'package demo\n')
        self.assertFinding(self.repo.run(), self.FINDING)


class TestDependabotCoverage(ValidatorTestCase):
    """A manifest Dependabot has no block for is named, and fails nothing."""

    WARNING = 'Dependabot never updates this'
    ACTIONS_ONLY = (
        'version: 2\n'
        'updates:\n'
        "  - package-ecosystem: 'github-actions'\n"
        "    directory: '/'\n"
    )

    def config(self, *ecosystems: str) -> None:
        blocks = ''.join(f"  - package-ecosystem: '{e}'\n    directory: '/'\n" for e in ecosystems)
        self.repo.write('.github/dependabot.yml', self.ACTIONS_ONLY + blocks)

    def test_a_manifest_with_no_block_is_named_without_failing(self) -> None:
        self.config()
        self.repo.write('package.json', '{"name": "app"}\n')
        result = self.repo.run()
        self.assertClean(result)
        self.assertIn('no `npm` block', result.stdout)
        self.assertIn("directory: '/'", result.stdout)

    def test_a_manifest_with_its_block_says_nothing(self) -> None:
        self.config('npm')
        self.repo.write('package.json', '{"name": "app"}\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_a_nested_manifest_names_its_folder(self) -> None:
        self.config()
        self.repo.write('services/api/go.mod', 'module example.com/api\n')
        result = self.repo.run()
        self.assertIn('no `gomod` block', result.stdout)
        self.assertIn("directory: '/services/api'", result.stdout)

    def test_uv_covers_a_python_project(self) -> None:
        self.config('uv')
        self.repo.write('pyproject.toml', '[project]\nname = "app"\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_a_uv_lock_beside_the_manifest_names_uv(self) -> None:
        self.config()
        self.repo.write('pyproject.toml', '[project]\nname = "app"\n')
        self.repo.write('uv.lock', 'version = 1\n')
        result = self.repo.run()
        self.assertIn('no `uv` block', result.stdout)
        self.assertNotIn('`pip`', result.stdout)

    def test_a_bun_lock_beside_the_manifest_names_bun(self) -> None:
        self.config()
        self.repo.write('package.json', '{"name": "app"}\n')
        self.repo.write('bun.lock', '{}\n')
        self.assertIn('no `bun` block', self.repo.run().stdout)

    def test_a_build_folder_is_not_advised(self) -> None:
        self.config('npm')
        self.repo.write('package.json', '{"name": "action"}\n')
        self.repo.write('dist/package.json', '{"type": "module"}\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_a_workspace_root_block_covers_its_members(self) -> None:
        self.config('npm')
        self.repo.write('package.json', '{"name": "mono", "workspaces": ["apps/*", "packages/*"]}\n')
        self.repo.write('apps/web/package.json', '{"name": "web"}\n')
        self.repo.write('packages/ui/package.json', '{"name": "ui"}\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_a_pnpm_workspace_root_block_covers_its_members(self) -> None:
        self.config('npm')
        self.repo.write('package.json', '{"name": "mono"}\n')
        self.repo.write('pnpm-workspace.yaml', "packages:\n  - 'apps/*'\n")
        self.repo.write('apps/web/package.json', '{"name": "web"}\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_without_a_workspace_a_nested_package_is_still_named(self) -> None:
        self.config('npm')
        self.repo.write('package.json', '{"name": "site"}\n')
        self.repo.write('tools/cli/package.json', '{"name": "cli"}\n')
        self.assertIn("/tools/cli", self.repo.run().stdout)

    def test_gradle_settings_sbt_and_the_dotnet_sdk_are_named(self) -> None:
        self.config()
        self.repo.write('settings.gradle.kts', 'rootProject.name = "app"\n')
        self.repo.write('build.sbt', 'scalaVersion := "3.7.0"\n')
        self.repo.write('global.json', '{"sdk": {"version": "9.0.100"}}\n')
        out = self.repo.run().stdout
        self.assertIn('no `gradle` block', out)
        self.assertIn('no `sbt` block', out)
        self.assertIn('no `dotnet-sdk` block', out)

    def test_a_project_file_by_its_suffix_is_nuget(self) -> None:
        self.config()
        self.repo.write('App/App.csproj', '<Project />\n')
        self.assertIn('no `nuget` block', self.repo.run().stdout)

    def test_each_ecosystem_is_named_once(self) -> None:
        self.config()
        self.repo.write('web/package.json', '{"name": "web"}\n')
        self.repo.write('docs-site/package.json', '{"name": "docs"}\n')
        self.assertEqual(self.repo.run().stdout.count('no `npm` block'), 1)

    def test_the_template_scripts_and_kept_code_are_left_out(self) -> None:
        self.config()
        self.repo.write('.github/scripts/requirements.txt', 'pyyaml==6.0.3\n')
        self.repo.write('vendor/lib/go.mod', 'module example.com/lib\n')
        self.repo.write('tests/fixtures/package.json', '{"name": "fixture"}\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_no_config_says_nothing(self) -> None:
        self.repo.write('package.json', '{"name": "app"}\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_a_block_for_other_folders_names_the_folders_it_misses(self) -> None:
        # A pip block for the template's scripts says nothing of a requirements.txt at the root.
        self.repo.write('.github/dependabot.yml', self.ACTIONS_ONLY
                        + "  - package-ecosystem: 'pip'\n    directory: '/.github/scripts'\n")
        self.repo.write('requirements.txt', 'requests==2.33.0\n')
        result = self.repo.run()
        self.assertClean(result)
        self.assertIn('the `pip` block in .github/dependabot.yml covers none of /', result.stdout)

    def test_every_uncovered_folder_of_a_monorepo_is_named_once(self) -> None:
        self.repo.write('.github/dependabot.yml', self.ACTIONS_ONLY
                        + "  - package-ecosystem: 'npm'\n    directory: '/apps/web'\n")
        for app in ('web', 'api', 'admin'):
            self.repo.write(f'apps/{app}/package.json', '{"name": "x"}\n')
        result = self.repo.run()
        self.assertEqual(result.stdout.count(self.WARNING), 1)
        self.assertIn('/apps/api', result.stdout)
        self.assertIn('/apps/admin', result.stdout)
        self.assertNotIn('/apps/web,', result.stdout)

    def test_a_glob_in_directories_covers_every_folder_it_matches(self) -> None:
        self.repo.write('.github/dependabot.yml', self.ACTIONS_ONLY
                        + "  - package-ecosystem: 'npm'\n    directories: ['/apps/*']\n")
        for app in ('web', 'api'):
            self.repo.write(f'apps/{app}/package.json', '{"name": "x"}\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_several_folders_with_no_block_are_offered_as_directories(self) -> None:
        self.config()
        self.repo.write('web/package.json', '{"name": "web"}\n')
        self.repo.write('docs-site/package.json', '{"name": "docs"}\n')
        self.assertIn("`directories:` listing", self.repo.run().stdout)

    def test_more_ecosystems_are_known(self) -> None:
        self.config()
        self.repo.write('Project.toml', 'name = "Pkg"\n')
        self.repo.write('.pre-commit-config.yaml', 'repos: []\n')
        self.repo.write('infra/main.tf', 'terraform {}\n')
        stdout = self.repo.run().stdout
        for ecosystem in ('julia', 'pre-commit', 'terraform'):
            self.assertIn(f'no `{ecosystem}` block', stdout)

    def test_bun_covers_a_package_json(self) -> None:
        self.config('bun')
        self.repo.write('package.json', '{"name": "app"}\n')
        self.assertNotIn(self.WARNING, self.repo.run().stdout)

    def test_a_composite_action_asks_for_its_folder(self) -> None:
        self.config()
        self.repo.write('.github/actions/setup-thing/action.yml', "name: 'Setup'\n")
        self.assertIn("`directories: ['/', '/.github/actions/*']`", self.repo.run().stdout)

    def test_a_composite_action_covered_by_a_glob_says_nothing(self) -> None:
        self.repo.write('.github/dependabot.yml', self.ACTIONS_ONLY.replace(
            "    directory: '/'\n", "    directories: ['/', '/.github/actions/*']\n"))
        self.repo.write('.github/actions/setup-thing/action.yml', "name: 'Setup'\n")
        self.assertNotIn('composite action', self.repo.run().stdout)

    def test_the_menu_names_every_ecosystem_the_check_can_print(self) -> None:
        spec = importlib.util.spec_from_file_location('validator', SCRIPT)
        validator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validator)
        printed = {e for wanted in (*validator.MANIFESTS.values(), *validator.SUFFIXES.values()) for e in wanted}
        menu = (SCRIPT.parents[1] / 'dependabot.yml').read_text(encoding='utf-8')
        listed = {line.split()[1] for line in menu.splitlines() if line.startswith('  #   ')}
        listed |= {line.split()[3] for line in menu.splitlines() if line.startswith('  #   ') and len(line.split()) > 3}
        self.assertEqual(printed - listed, set())


class TestGitUnavailable(unittest.TestCase):
    """A git that cannot answer must say so, not raise."""

    def test_outside_a_checkout_it_explains_itself(self) -> None:
        root = pathlib.Path(tempfile.mkdtemp(prefix='validate-nogit-'))
        self.addCleanup(shutil.rmtree, root, True)
        scripts = root / '.github/scripts'
        scripts.mkdir(parents=True)
        (scripts / 'validate-repository.py').write_text(
            SCRIPT.read_text(encoding='utf-8'), encoding='utf-8')

        result = subprocess.run(
            [sys.executable, '.github/scripts/validate-repository.py'],
            cwd=root, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('Traceback', result.stderr)
        self.assertIn('::error::', result.stdout)
        self.assertIn('unverified rather than clean', result.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
