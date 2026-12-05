#!/usr/bin/env python3
# fmt: off
# SPDX-FileCopyrightText: 2026 Tanner Golden
# SPDX-License-Identifier: MIT
"""Validate this repository's own configuration.

WHY THIS EXISTS. The `ci` job in `checks.yml` fails when lint, test and
build all resolve to
nothing, because a check that checked nothing must not report green. A
scaffold with no source code in it yet would trip that on its first run -
but "no source code" is not the same as "nothing to validate". Every file
that decides how this repository behaves is here from the start, and a typo
in any of them breaks something quietly.

So this is the placeholder that is not a placeholder. It runs as the
`lint-command`, and keeps running there beside your project's real linter
once you add one, since what it checks stays true afterwards.

WHAT IT DOES NOT DO. It never parses source code, beyond looking for Rust's
and Zig's inline tests, and it knows nothing about any language beyond the names test
files take. It does hold every text file to the layout rules .editorconfig
sets, but never one a person does not write: a file .gitattributes marks
`linguist-generated` or `linguist-vendored`, one under a fixtures, testdata
or snapshot folder, or one marked `-text` or `-whitespace`. Link checking
and spelling are separate jobs in the called workflow already; workflow
semantics and security are the `lint` job. This covers the gap between them:
the configuration files nothing else parses.
In the template alone, it also holds the owner's half of docs/Prompts.md
still, since every generated repository's own prompts live there.

It also catches a placeholder the template left for initialisation to
replace, once initialisation has run and it is still there: a contact link
still naming the owner-and-repository placeholder, or a CODEOWNERS rule
naming `@your-org/your-team`.
Each is a broken link or an owner that does not exist, and neither says so
on its own.

And it holds every document's footer to linking its licence from the
repository root, as `[LICENSE](/LICENSE)`, rather than naming the licence,
which goes stale the day the licence changes.

Two more guard what a repository can hold. Compiled code, which no reviewer
can read, fails wherever it is committed, and so does the vulnerability
issue form in a repository that has become public, where an issue filed
through it is published the moment it is filed.

And it holds a project to tests of its own. Once a folder where an
ecosystem keeps its code, such as src/, lib/ or cmd/, holds code, a test
must exist wherever that ecosystem keeps its tests.

And it holds the workflows to rules that fail in silence when broken. A
trigger that has to follow the default branch names no branch, since the
default changes with each phase. 🚨 CI Failure Alerts watches every
scheduled workflow, since nothing else would say that one failed. A
schedule a job compares itself with is one of the file's own crons. And a
composite action in .github/actions/ pins what it uses, as a workflow does.

The tests rule, the workflow rules and a committed Erlang .beam file
arrived within this major, so in a generated repository they
warn, and they fail only from the next major. In the template, they fail
now.

Exits non-zero on the first category with findings, listing all of them.
Annotations are emitted in GitHub's format when running under Actions, so
findings land on the file and line in the diff.
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
IN_ACTIONS = os.environ.get('GITHUB_ACTIONS') == 'true'

problems: list[str] = []
# Said, and never failed on: a choice the owner may have made on purpose.
warnings: list[str] = []


def report(path: pathlib.Path, line: int | None, message: str) -> None:
    rel = path.relative_to(ROOT).as_posix()
    where = f'{rel}:{line}' if line else rel
    problems.append(f'{where}: {message}')
    if IN_ACTIONS:
        pos = f',line={line}' if line else ''
        print(f'::error file={rel}{pos}::{message}')


def warn(path: pathlib.Path, message: str, line: int | None = None) -> None:
    rel = path.relative_to(ROOT).as_posix()
    where = f'{rel}:{line}' if line else rel
    warnings.append(f'{where}: {message}')
    if IN_ACTIONS:
        pos = f',line={line}' if line else ''
        print(f'::warning file={rel}{pos}::{message}')


def report_from_v2(path: pathlib.Path, line: int | None, message: str) -> None:
    """A rule this major added: it fails the template, and warns a generated repository.

    The standards hold a default that starts failing a build that was green
    for the next major, and a generated repository receives this script
    through 🔄 Template Sync within the major. So the template, where
    `.github/TEMPLATE_INIT` exists, keeps itself to the rule now, and every
    repository built from it hears of it first.
    """
    if (ROOT / TEMPLATE_INIT).exists():
        report(path, line, message)
    else:
        warn(path, f'{message}. A warning in this major; from the next, a failure', line)


class GitUnavailable(Exception):
    """git could not answer, so nothing below it can be trusted."""


def git(*args: str, stdin: str | None = None) -> str:
    """Run git, failing the way this script fails everywhere else.

    Every other failure mode here prints one line saying what went wrong.
    These two calls raised instead, so running outside a checkout - or on a
    runner where the checkout step failed - produced a Python traceback where
    every neighbouring error produces a sentence.
    """
    try:
        return subprocess.run(
            ['git', *args],
            cwd=ROOT, input=stdin, check=True, capture_output=True, text=True,
        ).stdout
    except FileNotFoundError:
        raise GitUnavailable('git is not on PATH')
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or '').strip().splitlines()
        raise GitUnavailable(
            f"`git {' '.join(args)}` failed: {detail[0] if detail else 'no output'}"
        )


def tracked_files() -> list[pathlib.Path]:
    return [ROOT / p for p in git('ls-files', '-z').split('\0') if p]


def attributes(paths: list[pathlib.Path]) -> dict[str, dict[str, str]]:
    """Ask git what each file IS, rather than guessing from its extension.

    .gitattributes already declares which files are binary and which need
    CRLF. Mirroring those declarations in a second list here meant keeping
    two answers in step by hand, and they had already drifted: the list
    covered 14 suffixes where .gitattributes marked about forty, so
    committing `assets/branding/logo.avif` - a suffix .gitattributes calls
    binary, into the directory that exists for it - failed the run with
    "not valid UTF-8".

    One call for every path, not one per path.
    """
    if not paths:
        return {}
    rels = [p.relative_to(ROOT).as_posix() for p in paths]
    out = git('check-attr', '--stdin', '-z', 'text', 'eol', 'whitespace', 'filter', REVIEWED_BINARY,
              *NOT_HAND_WRITTEN, LANGUAGE, stdin='\0'.join(rels) + '\0')
    fields = out.split('\0')
    found: dict[str, dict[str, str]] = {}
    for i in range(0, len(fields) - 2, 3):
        found.setdefault(fields[i], {})[fields[i + 1]] = fields[i + 2]
    return found


# ⚠️ A FILE NOBODY WRITES BY HAND IS NOT HELD TO HOW A PERSON WRITES. Code
# vendored from somewhere else, a bundle or lockfile a tool writes, a test's
# snapshot or fixture and a data file are kept exactly as they arrived, and
# editing one to pass a rule here breaks it: a vendored tree fails a build
# that verifies it, a snapshot no longer matches, a CSV gains a row. So the
# layout and parse rules skip a file .gitattributes marks generated or
# vendored, as GitHub's language statistics read those marks, one marked
# `-whitespace`, and one under a folder that by its name holds such files. A
# data file is marked `-text`, which makes it binary to git and to this.
NOT_HAND_WRITTEN = ('linguist-generated', 'linguist-vendored')
NOT_HAND_WRITTEN_FOLDERS = {'fixtures', '__fixtures__', 'testdata', '__snapshots__', 'snapshots'}
# Written whole by the tool that makes them, which a person never lays out:
# a drawing exported as SVG, a test snapshot, a source map.
NO_LAYOUT_SUFFIXES = {'.svg', '.snap', '.map'}
MARK_IT = ('A file nobody writes by hand, such as vendored code, a tool\'s output or a data file, need not meet '
           'these rules: mark its path in .gitattributes `linguist-vendored=true` or `linguist-generated=true`, '
           'or `-text` for data, as the commented lines there show.')


def hand_written(rel: pathlib.PurePosixPath, attrs: dict[str, str]) -> bool:
    """Whether a person writes this file, so the layout and parse rules apply to it."""
    if any(attrs.get(name) in ('set', 'true') for name in NOT_HAND_WRITTEN):
        return False
    return not any(part.lower() in NOT_HAND_WRITTEN_FOLDERS for part in rel.parts[:-1])


# What `git ls-files --eol` can say of a file's line endings in the index.
# Anything else, such as `-text`, says nothing about them.
STORED_EOLS = {'lf', 'crlf', 'mixed', 'none'}


def stored_eols() -> dict[str, str]:
    """Ask git how it STORES each file's line endings, not how it checked them out.

    A Windows clone with core.autocrlf=true checks every text file out with
    CRLF and stores it with LF, so reading the working file reported every
    file in the repository, when nothing a push would carry was wrong. The
    index column of `git ls-files --eol` is what a push carries. A git too
    old to answer leaves this empty, and each file is read instead.
    """
    try:
        out = git('ls-files', '--eol', '-z')
    except GitUnavailable:
        return {}
    found: dict[str, str] = {}
    for entry in out.split('\0'):
        info, tab, rel = entry.partition('\t')
        if tab and info.startswith('i/'):
            found[rel] = info.split()[0][2:]
    return found


def is_text(path: pathlib.Path, attrs: dict[str, str], raw: bytes) -> bool:
    """Whether this file is ours to read as text.

    Two answers, because either alone leaves a gap. `text: unset` is
    .gitattributes saying binary outright. A NUL byte is the heuristic git
    itself falls back on under `text=auto`, which covers a binary file whose
    suffix nobody has declared yet.
    """
    return attrs.get('text') != 'unset' and b'\0' not in raw


def read(path: pathlib.Path, raw: bytes) -> str | None:
    """Decode as UTF-8, reporting rather than raising when it is not."""
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError as exc:
        report(path, None, f'not valid UTF-8: {exc}')
        return None


# VS Code, dev containers and much of the JavaScript tooling read JSONC -
# JSON that allows comments and a trailing comma. Their files are genuinely
# valid; a strict parser is the one that is wrong, and the tsconfig.json
# `tsc --init` writes is full of comments, so every TypeScript project failed.
# A file is JSONC by the folder it is in, by its name, or by a suffix that
# means nothing else. Babel reads `.babelrc.json` as JSON5, which allows more
# still; `.babelrc` itself stays unread, as it always was, rather than start
# failing on JSON5 that Babel accepts. Comments are blanked rather than
# deleted so that a reported line number still points at the right line.
# Any other `.json` file a tool reads with comments, such as nx.json, is
# declared JSONC in .gitattributes with `linguist-language=JSON-with-Comments`,
# the mark GitHub's own highlighting reads.
JSONC_DIRS = {'.vscode', '.devcontainer'}
JSONC_NAMES = {'devcontainer.json', '.devcontainer.json', '.eslintrc.json', '.babelrc.json',
               'babel.config.json', 'turbo.json', 'deno.json', 'api-extractor.json', 'tslint.json',
               '.oxlintrc.json', 'language-configuration.json'}
LANGUAGE = 'linguist-language'
JSONC_LANGUAGE = 'JSON-with-Comments'
JSONC_SUFFIXES = {'.jsonc', '.code-workspace', '.code-snippets'}
JSCONFIG = re.compile(r'^[jt]sconfig.*\.json$')


def is_jsonc(rel: pathlib.PurePosixPath) -> bool:
    suffix = rel.suffix.lower()
    if suffix in JSONC_SUFFIXES:
        return True
    return suffix == '.json' and (rel.name in JSONC_NAMES or bool(JSCONFIG.match(rel.name))
                                  or any(part in JSONC_DIRS for part in rel.parts[:-1]))


def strip_jsonc(text: str) -> str:
    """JSONC as plain JSON: comments and trailing commas blanked, every string left as written.

    A `//` inside a string, as in every URL, is not a comment, and a comma
    inside one is not a trailing comma.
    """
    out: list[str] = []
    i, n = 0, len(text)
    in_string = escaped = False
    comma = None  # where in `out` a comma waits to learn whether it trails
    last = ''  # the last character outside a string and a comment
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
        elif text.startswith('//', i):
            while i < n and text[i] != '\n':
                out.append(' ')
                i += 1
        elif text.startswith('/*', i):
            while i < n and not text.startswith('*/', i):
                out.append('\n' if text[i] == '\n' else ' ')
                i += 1
            # Only blank the terminator if there IS one. Appending it
            # unconditionally put two characters past the file's final newline
            # and invented a line that does not exist, so the reported line
            # landed outside the file - and GitHub silently drops an
            # annotation whose line is out of range, losing the finding.
            if i < n:
                out.append('  ')
                i += 2
        else:
            if ch in '}]' and comma is not None:
                out[comma] = ' '
            if not ch.isspace():
                # A comma straight after an opening bracket or another comma
                # trails nothing, and stays for the parser to report.
                comma = len(out) if ch == ',' and last not in ('', '{', '[', ',') else None
                last = ch
            in_string = ch == '"'
            out.append(ch)
            i += 1
    return ''.join(out)


def clamp_line(text: str, line: int | None) -> int | None:
    """Keep a reported line inside the file it refers to.

    A parser that fails at END of input reports the line after the last one -
    `{` with an unterminated comment is a 4-line file whose error is at line 5.
    GitHub silently DROPS an annotation whose line is out of range, so the
    finding vanishes from the diff instead of landing on the last line, which
    is the one place the reader would look.
    """
    if line is None:
        return None
    return max(1, min(line, len(text.splitlines()) or 1))


def check_json(path: pathlib.Path, text: str, jsonc: bool) -> None:
    try:
        # A byte order mark is not JSON's, but .NET's generators write one,
        # launchSettings.json among them, and every tool that reads it allows it.
        text = text.removeprefix('\ufeff')
        json.loads(strip_jsonc(text) if jsonc else text)
    except json.JSONDecodeError as exc:
        kind = 'JSONC' if jsonc else 'JSON'
        hint = ('' if jsonc else f'. If a tool reads this file with comments, mark it in .gitattributes '
                                 f'`{LANGUAGE}={JSONC_LANGUAGE}`')
        report(path, clamp_line(text, exc.lineno), f'invalid {kind}: {exc.msg}{hint}')


@functools.cache
def yaml_loader() -> type:
    """A safe loader that reads a tag it does not know as the data it is written as.

    Tools give YAML tags of their own: mkdocs.yml `!ENV`, CloudFormation and
    SAM `!Ref`, `!GetAtt` and `!Sub`, Ansible `!vault`, Symfony
    `!tagged_iterator`, Compose `!reset` and `!override`. Each file is valid
    YAML for the tool that reads it, and `safe_load` refused every one, since
    it knows only the standard tags. This one still builds those, and builds
    any other tag as the plain scalar, list or mapping it carries, so a
    syntax error is still an error and no tag can run anything.
    """
    import yaml  # runner-provided; see the guard in main()

    class TagTolerantLoader(yaml.SafeLoader):
        pass

    def as_written(loader: yaml.SafeLoader, node: yaml.Node) -> object:
        if isinstance(node, yaml.ScalarNode):
            return loader.construct_scalar(node)
        if isinstance(node, yaml.SequenceNode):
            return loader.construct_sequence(node)
        return loader.construct_mapping(node)

    TagTolerantLoader.add_constructor(None, as_written)
    return TagTolerantLoader


# TEMPLATED YAML IS NOT YAML UNTIL IT IS RENDERED. A Helm chart's templates
# are Go templates that print YAML, and a conda recipe's meta.yaml is Jinja,
# so a line such as `{{- if .Values.enabled }}` or `{% set version = "1.0" %}`
# is no YAML at all. A Helm template is known by where it is, in the
# templates/ folder of a chart, which holds Chart.yaml, and is not parsed.
# Any other file is, and one that fails is let go only when it carries a
# template's own marks: a `{%` statement, or a line that opens with `{{`. A
# workflow's `${{ }}` sits inside a value, which parses, so it is never one.
TEMPLATE_LINE = re.compile(r'^[ \t]*\{\{', re.M)


def is_helm_template(rel: pathlib.PurePosixPath, charts: set[pathlib.PurePosixPath]) -> bool:
    return any(folder.name == 'templates' and folder.parent in charts for folder in rel.parents)


def check_yaml(path: pathlib.Path, text: str) -> None:
    import yaml  # runner-provided; see the guard in main()

    try:
        # Every document, because an issue form or a multi-document config
        # can be valid up to a separator and broken after it. Composed, not
        # loaded: the question is whether the file is YAML, and building
        # Python values from it also judged the values, so a date such as
        # `0000-00-00` in a seed file, which YAML allows, crashed the script
        # with a traceback that named no file.
        list(yaml.compose_all(text, Loader=yaml_loader()))
    except yaml.YAMLError as exc:
        # Jinja, Go templates and ERB, which Rails runs over config/*.yml.
        if '{%' in text or '<%' in text or TEMPLATE_LINE.search(text):
            return
        mark = getattr(exc, 'problem_mark', None)
        line = mark.line + 1 if mark else None
        detail = getattr(exc, 'problem', None) or str(exc).splitlines()[0]
        report(path, clamp_line(text, line), f'invalid YAML: {detail}')


# A ref that is a branch moves under you; a bare `uses:` has no ref at all.
# Neither is acceptable in a workflow that runs with this repository's token.
#
# `re.I` because a commit SHA is hex either way, and the `$` anchor means the
# quotes have to come off first - see `unquote` below.
UNPINNED = re.compile(r'^\s*(?:-\s*)?uses:\s*([^\s#]+)\s*(?:#.*)?$')
PINNED_REF = re.compile(r'@(?:[0-9a-f]{40}|v\d+(?:\.\d+){0,2})$', re.I)


def unquote(ref: str) -> str:
    """Strip the YAML quoting the pattern captured but the ref does not have.

    `uses: 'actions/checkout@v4'` is valid YAML, correctly pinned, and the
    dominant scalar style in these workflows. Matched raw against a `$`-anchored
    pattern, the trailing quote meant nothing ever looked pinned, and a properly
    pinned action was reported as "pinned to a branch" - a message that is not
    merely unhelpful but the opposite of true.
    """
    for quote in ("'", '"'):
        if len(ref) >= 2 and ref.startswith(quote) and ref.endswith(quote):
            return ref[1:-1]
    return ref


def check_pins(path: pathlib.Path, text: str, say=None) -> None:
    say = say or report
    for number, line in enumerate(text.splitlines(), start=1):
        match = UNPINNED.match(line)
        if not match:
            continue
        ref = unquote(match.group(1))
        if ref.startswith('./') or ref.startswith('docker://'):
            continue
        if '@' not in ref:
            say(path, number, f'`{ref}` has no ref: pin it to a tag or a commit; the lint job asks a third-party action for a full commit SHA, with its tag in a trailing comment')
        elif not PINNED_REF.search(ref):
            say(path, number, f'`{ref}` is pinned to a branch: use a tag or a commit; the lint job asks a third-party action for a full commit SHA, with its tag in a trailing comment')


# A TRIGGER CANNOT FOLLOW THE DEFAULT BRANCH, SO IT NAMES NONE. A filter is
# read before any job runs, and the default branch changes with each phase
# of a repository: Experimental, then Development, then Release. A workflow
# whose jobs pick the default out at run time, by
# `github.event.repository.default_branch`, stops starting the day another
# branch becomes the default if its push trigger lists the branches it runs
# on, and a workflow_run trigger that lists them stops following runs on the
# new default. Neither says a word. `branches-ignore: ['*/**']` names no
# branch: it leaves out every name with a slash, which every topic branch
# has and no long-lived branch does. A list holding `*` or `**` matches
# every long-lived branch, so it follows the default as well.
DEFAULT_BRANCH = 'github.event.repository.default_branch'
EVERY_LONG_LIVED_BRANCH = {'*', '**'}
NO_TOPIC_BRANCHES = "branches-ignore: ['*/**']"

# EVERY SCHEDULED WORKFLOW IS WATCHED. Nothing waits on a scheduled run, so
# one that fails goes unheard unless 🚨 CI Failure Alerts watches it, and its
# watch list matches on each workflow's `name:`, where a name it lacks is not
# an error either. A repository without the alert has chosen not to be told,
# and is not held to it.
ALERTS = '.github/workflows/ci-failure-alert.yml'


def node_get(node: object, key: str) -> tuple[object, object]:
    """The key and value nodes for `key` in a composed YAML mapping, or two Nones."""
    import yaml  # runner-provided; see the guard in main()

    if isinstance(node, yaml.MappingNode):
        for k, v in node.value:
            if isinstance(k, yaml.ScalarNode) and k.value == key:
                return k, v
    return None, None


def scalars(node: object) -> list[str]:
    """A scalar node, or a list of them, as the strings they hold."""
    import yaml  # runner-provided; see the guard in main()

    if isinstance(node, yaml.ScalarNode):
        return [node.value]
    if isinstance(node, yaml.SequenceNode):
        return [item.value for item in node.value if isinstance(item, yaml.ScalarNode)]
    return []


def names_its_branches(trigger: object) -> object:
    """The `branches:` key of a trigger that lists branches by name, or None."""
    key, value = node_get(trigger, 'branches')
    if key is None or EVERY_LONG_LIVED_BRANCH & set(scalars(value)):
        return None
    return key


def gates_on_default_branch(workflow: object) -> bool:
    """Whether a job here, or a step in one, runs only as the default branch decides."""
    import yaml  # runner-provided; see the guard in main()

    _, jobs = node_get(workflow, 'jobs')
    if not isinstance(jobs, yaml.MappingNode):
        return False
    for _, job in jobs.value:
        conditions = [node_get(job, 'if')[1]]
        _, steps = node_get(job, 'steps')
        if isinstance(steps, yaml.SequenceNode):
            conditions += [node_get(step, 'if')[1] for step in steps.value]
        if any(DEFAULT_BRANCH in value for condition in conditions for value in scalars(condition)):
            return True
    return False


# A JOB THAT COMPARES THE SCHEDULE NAMES A CRON THE FILE HAS. A workflow with
# two schedules tells them apart with `github.event.schedule == '...'`, and
# a cron retuned without that literal skips the job on every scheduled run
# while the workflow stays green.
SCHEDULE_LITERAL = re.compile(r'''github\.event\.schedule\s*[!=]=\s*(['"])(.+?)\1''')
CRON_LINE = re.compile(r'''^\s*-?\s*cron:\s*(['"]?)(.+?)\1\s*(?:#.*)?$''', re.MULTILINE)


def check_schedule_literals(workflows: dict[pathlib.Path, str]) -> None:
    for path, text in workflows.items():
        crons = {' '.join(match.group(2).split()) for match in CRON_LINE.finditer(text)}
        for number, line in enumerate(text.splitlines(), start=1):
            for match in SCHEDULE_LITERAL.finditer(line):
                if ' '.join(match.group(2).split()) not in crons:
                    report_from_v2(path, number, f"`{match.group(2)}` is compared with the schedule, but no "
                                                 '`cron:` in this file names it, so the step or job it '
                                                 'guards never runs on a schedule: make the two match')


def check_triggers(workflows: dict[pathlib.Path, str]) -> None:
    import yaml  # runner-provided; see the guard in main()

    parsed: dict[pathlib.Path, object] = {}
    for path, text in workflows.items():
        try:
            parsed[path] = yaml.compose(text, Loader=yaml_loader())
        except yaml.YAMLError:
            continue  # reported already, as invalid YAML
    for path, workflow in parsed.items():
        _, on = node_get(workflow, 'on')
        key = names_its_branches(node_get(on, 'push')[1])
        if key is not None and gates_on_default_branch(workflow):
            report_from_v2(path, key.start_mark.line + 1,
                   'the push trigger names its branches, so when the default moves to another branch, as it '
                   'does with each phase, no push starts the jobs here that run on the default branch alone: '
                   f'leave out topic branches instead, with `{NO_TOPIC_BRANCHES}`')
        # 🚨 CI Failure Alerts follows the default branch however its jobs
        # decide, since it escalates a failure only on a long-lived branch.
        # A project's own workflow_run, such as a deploy that follows CI on
        # `main`, is held to this only when its jobs say they follow it too.
        key = names_its_branches(node_get(on, 'workflow_run')[1])
        if key is not None and (path == ROOT / ALERTS or gates_on_default_branch(workflow)):
            report_from_v2(path, key.start_mark.line + 1,
                   'the workflow_run trigger names its branches, so when the default moves to another branch, '
                   'as it does with each phase, runs there no longer start this one: leave out topic branches '
                   f'instead, with `{NO_TOPIC_BRANCHES}`')
    check_watched(parsed)


def check_watched(parsed: dict[pathlib.Path, object]) -> None:
    alerts = ROOT / ALERTS
    if alerts not in parsed:
        return
    _, on = node_get(parsed[alerts], 'on')
    watched = set(scalars(node_get(node_get(on, 'workflow_run')[1], 'workflows')[1]))
    for path, workflow in parsed.items():
        _, on = node_get(workflow, 'on')
        schedule, _ = node_get(on, 'schedule')
        if path == alerts or schedule is None:
            continue
        # A workflow without a name goes by its path, to GitHub and so to the list.
        key, name = node_get(workflow, 'name')
        title = next(iter(scalars(name)), '') or path.relative_to(ROOT).as_posix()
        if title not in watched:
            report_from_v2(path, (key or schedule).start_mark.line + 1,
                   f'this workflow runs on a schedule, but {ALERTS} does not watch `{title}`, so a run '
                   'that fails goes unheard: add the name to its `workflow_run.workflows`')


# .editorconfig sets `[*.md] trim_trailing_whitespace = false`, because two
# trailing spaces are Markdown's hard line break. There they are syntax, not
# noise - and every seeded document is Markdown. A patch is the same: each
# line carries the patched file's own text, trailing spaces included, and an
# empty context line is a single space, so a patch trimmed of them no longer
# matches what it patches. R Markdown and Quarto take Markdown's hard break,
# and in a TSV a trailing tab is an empty last field. These are rules about language, not about the
# file's storage, so .gitattributes cannot answer them.
TRAILING_WS_EXEMPT_SUFFIXES = {'.md', '.mdx', '.markdown', '.rmd', '.qmd', '.patch', '.diff', '.tsv'}


def check_whitespace(path: pathlib.Path, text: str, eol: str, stored: str) -> None:
    """The parts of .editorconfig a parser cannot enforce on its own.

    `eol` is what .gitattributes says this file needs. Windows scripts are
    declared `eol=crlf` there, so git checks them out with CRLF: failing them
    demanded a file that cannot exist, since satisfying the linter violated
    .gitattributes and satisfying .gitattributes reddened the required `ci`
    check. Asking git rather than keeping a second list of suffixes here means
    the exemption follows whatever .gitattributes declares, including
    extensions nobody has thought of yet.

    `stored` is how git stores the file's line endings, from `stored_eols`;
    where git cannot say, the file itself is read.
    """
    suffix = path.suffix.lower()
    crlf = stored in ('crlf', 'mixed') if stored in STORED_EOLS else '\r\n' in text
    if crlf and eol != 'crlf':
        report(path, None, 'CRLF line endings; this repository is LF only')
    if text and not text.endswith('\n'):
        report(path, len(text.splitlines()), 'no newline at end of file')
    if suffix in TRAILING_WS_EXEMPT_SUFFIXES:
        return
    for number, line in enumerate(text.splitlines(), start=1):
        if line != line.rstrip():
            report(path, number, 'trailing whitespace')


# Placeholders the template ships for initialisation, or the owner, to
# replace. While `.github/TEMPLATE_INIT` exists the repository is the template
# itself, or one not yet initialised, and they are expected; once it is gone,
# one left behind is a defect.
TEMPLATE_INIT = '.github/TEMPLATE_INIT'

# ⚠️ BUILT IN TWO HALVES, ON PURPOSE. Initialisation replaces the contact
# link's placeholder with this repository's name in every text file it
# reads, this one included, and 🔄 Template Sync does the same to every file
# it brings. Written whole here, the placeholder would become the
# repository's own name, and the check would then fail the link that
# initialisation filled in correctly.
CONTACT_PLACEHOLDER = 'OWNER' + '/' + 'REPOSITORY'


def check_placeholders(path: pathlib.Path, text: str) -> None:
    rel = path.relative_to(ROOT).as_posix()
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith('#'):
            continue
        if rel == '.github/ISSUE_TEMPLATE/config.yml' and CONTACT_PLACEHOLDER in line:
            report(path, number,
                   f'the contact link still names {CONTACT_PLACEHOLDER}, so it 404s: '
                   'put this repository there, as initialisation would have')
        if rel == '.github/CODEOWNERS' and '@your-org/your-team' in line:
            report(path, number,
                   'this rule names @your-org/your-team, which owns nothing: '
                   'name a real @user or @org/team with write access, or comment the rule out')


# A FOOTER LINKS ITS LICENCE AND NAMES NONE. "Distributed under the MIT
# License." is true only until the licence changes, and then it is wrong on
# every page at once, here and in every repository generated from this one,
# with nothing to say so. The footer links to the file instead, from the
# repository root, which GitHub resolves on any branch and from any folder:
# a seed copied out of docs/templates/ to another depth keeps its link, and
# the link names no repository, so it holds in a fork or after a rename. The
# standards' styling guide sets the clause; this holds every page to it.
#
# Only the footer, as every page here lays it out: after the page's last
# `---`, the centered block that closes it, with nothing after but blank
# lines and comments. Any line carrying the clause used to count, so a
# README saying in its body that the project is distributed under a named
# licence failed, though no footer was wrong.
LICENCE_CLAUSE = 'Distributed under the terms in [LICENSE](/LICENSE).'
FOOTER_CLAUSE = re.compile(r'distributed under', re.I)
ROOT_LICENCE_LINK = re.compile(r'\]\(/(?:LICEN[CS]E|COPYING)[^)/]*\)')
MARKDOWN_LINK = re.compile(r'\[[^\]]*\]\([^)]*\)')
NAMED_LICENCE = re.compile(r'\b(?:MIT|Apache|A?GPL|LGPL|BSD|MPL|ISC|Unlicense|CC0|EPL)\b', re.I)
CODE_FENCE = re.compile(r'^\s*(`{3,}|~{3,})')
INLINE_CODE = re.compile(r'(`+)(?:(?!\1).)+?\1')
THEMATIC_BREAK = re.compile(r'^ {0,3}-{3,}\s*$')
CENTERED_BLOCK = re.compile(r'^\s*<(?:div|p)\b[^>]*\balign=["\']?center\b', re.I)
CLOSES_BLOCK = re.compile(r'</(?:div|p)>\s*$', re.I)
COMMENT_LINE = re.compile(r'^\s*<!--.*-->\s*$')


def footer_start(lines: list[str], prose: list[bool]) -> int | None:
    """The index of the line that opens the footer, or None for a page without one."""
    breaks = [i for i, line in enumerate(lines) if prose[i] and THEMATIC_BREAK.match(line)]
    if not breaks:
        return None
    end = len(lines) - 1
    while end > breaks[-1] and (not lines[end].strip() or COMMENT_LINE.match(lines[end])):
        end -= 1
    if end == breaks[-1] or not prose[end] or not CLOSES_BLOCK.search(lines[end]):
        return None
    opens = [i for i in range(breaks[-1] + 1, end + 1) if prose[i] and CENTERED_BLOCK.match(lines[i])]
    return opens[-1] if opens else None


def check_footer(path: pathlib.Path, text: str) -> None:
    """Each line of a Markdown file's footer carrying the licence clause, outside code."""
    lines = text.splitlines()
    prose: list[bool] = []
    fence = None
    for line in lines:
        marker = CODE_FENCE.match(line)
        if fence:
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence):
                fence = None
            prose.append(False)
        elif marker:
            fence = marker.group(1)
            prose.append(False)
        else:
            prose.append(True)
    start = footer_start(lines, prose)
    if start is None:
        return
    for number in range(start + 1, len(lines) + 1):
        if not prose[number - 1]:
            continue
        clause = INLINE_CODE.sub('', lines[number - 1])
        if not FOOTER_CLAUSE.search(clause):
            continue
        named = NAMED_LICENCE.search(MARKDOWN_LINK.sub('', clause))
        if named:
            report(path, number,
                   f'the footer names its licence, {named.group(0)}, which goes stale the day the licence '
                   f'changes: link the file instead, as `{LICENCE_CLAUSE}`')
        elif not ROOT_LICENCE_LINK.search(clause):
            report(path, number,
                   'the footer does not link its licence from the repository root, the one link that holds '
                   f'from any folder: write `{LICENCE_CLAUSE}`')


# NO COMPILED CODE IS COMMITTED. Nobody can review a binary, so a pull
# request that adds one asks every reviewer to trust what they cannot read,
# and a build output committed by mistake goes stale the moment its source
# changes (OpenSSF baseline OSPS-QA-05). Each is recognised by how it starts,
# so a rename does not hide it, and by suffix where the format has no fixed
# start. The build tools' wrapper jars, which their projects commit by
# design, pass. A binary a project must keep, such as a test fixture, is
# marked `reviewed-binary` in .gitattributes, where the exception is in plain
# sight of every reviewer.
REVIEWED_BINARY = 'reviewed-binary'
EXECUTABLE_MAGIC = (
    (b'\x7fELF', 'an ELF executable or library'),
    (b'\xfe\xed\xfa\xce', 'a Mach-O executable or library'),
    (b'\xce\xfa\xed\xfe', 'a Mach-O executable or library'),
    (b'\xfe\xed\xfa\xcf', 'a Mach-O executable or library'),
    (b'\xcf\xfa\xed\xfe', 'a Mach-O executable or library'),
    (b'\xca\xfe\xba\xbe', 'a compiled Java class or a universal Mach-O binary'),
    (b'!<arch>\n', 'a static library'),
    (b'\x00asm', 'a WebAssembly module'),
)
EXECUTABLE_SUFFIXES = {
    '.exe', '.dll', '.so', '.dylib', '.class', '.jar', '.war', '.ear', '.pyc', '.pyo',
}
# Named after v1 shipped, so a repository holding one is warned until v2.
EXECUTABLE_SUFFIXES_FROM_V2 = {'.beam'}
WRAPPER_JARS = ('gradle/wrapper/gradle-wrapper.jar', '.mvn/wrapper/maven-wrapper.jar')

# A file Git LFS stores is committed as a pointer: a few lines of text naming
# the object the LFS server holds. A checkout that does not fetch LFS objects,
# as CI's does unless asked, holds only the pointer, and its suffix made it
# look like the binary it stands for. Only a pointer exactly as the LFS
# specification writes it passes, so a binary that merely opens with the
# pointer's first line is still reported.
LFS_POINTER = re.compile(
    rb'version https://git-lfs\.github\.com/spec/v1\n'
    rb'(?:ext-\d+-\w+ sha256:[0-9a-f]{64}\n)*'
    rb'oid sha256:[0-9a-f]{64}\n'
    rb'size \d+\n'
)


def executable_kind(raw: bytes, suffix: str) -> str | None:
    for magic, kind in EXECUTABLE_MAGIC:
        if raw.startswith(magic):
            return kind
    # A Windows binary opens with `MZ`, which plain text can too, so the PE
    # signature the header points at is what decides.
    if raw[:2] == b'MZ' and len(raw) >= 0x40:
        offset = int.from_bytes(raw[0x3C:0x40], 'little')
        if raw[offset:offset + 4] == b'PE\0\0':
            return 'a Windows executable or library'
    if suffix in EXECUTABLE_SUFFIXES | EXECUTABLE_SUFFIXES_FROM_V2:
        return f'a {suffix} file'
    return None


def check_executable(path: pathlib.Path, raw: bytes, attrs: dict[str, str]) -> None:
    rel = path.relative_to(ROOT).as_posix()
    if attrs.get(REVIEWED_BINARY) == 'set' or any(rel == j or rel.endswith('/' + j) for j in WRAPPER_JARS):
        return
    if LFS_POINTER.fullmatch(raw) or not raw or attrs.get('filter') == 'lfs':
        # A pointer, or an empty fixture: no code either way, whatever the suffix. A
        # clone that fetched the LFS object holds the binary CI sees as its pointer.
        return
    kind = executable_kind(raw, path.suffix.lower())
    if kind:
        suffix = path.suffix.lower()
        say = report_from_v2 if kind == f'a {suffix} file' and suffix in EXECUTABLE_SUFFIXES_FROM_V2 else report
        say(path, None,
            f'{kind} is committed, and nobody can review compiled code: build it in CI instead, '
            f'or mark a binary the project must keep, such as a test fixture, `{REVIEWED_BINARY}` '
            'in .gitattributes')


# A PUBLIC REPOSITORY KEEPS NO VULNERABILITY ISSUE FORM. The form is the
# intake a private repository needs, where an issue is as private as the
# repository. In a public one every issue is public, so a report filed
# through the form is published the moment it is filed. Initialisation
# deletes the form from a repository that is public when it is generated;
# one made public later keeps it, and this is what notices. The visibility
# comes from the event that started the run: a run whose event names no
# repository, such as a scheduled one, cannot tell, and skips this.
VULNERABILITY_FORM = '.github/ISSUE_TEMPLATE/Vulnerability-Report.yaml'
GOING_PUBLIC = ('https://github.com/tannergolden/standards/blob/v1/'
                'docs/introduction/What-You-Do-By-Hand.md#going-public')


def repository_is_public() -> bool:
    event = os.environ.get('GITHUB_EVENT_PATH')
    if not event:
        return False
    try:
        payload = json.loads(pathlib.Path(event).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    repository = payload.get('repository') if isinstance(payload, dict) else None
    if not isinstance(repository, dict):
        return False
    if 'visibility' in repository:
        return repository['visibility'] == 'public'
    return repository.get('private') is False


def check_vulnerability_form(tracked: list[pathlib.Path]) -> None:
    form = ROOT / VULNERABILITY_FORM
    if form in tracked and repository_is_public():
        report(form, None,
               'this repository is public, so an issue filed through this form is published the moment '
               'it is filed: delete the form, since private vulnerability reporting takes reports here, '
               f'and see what else going public needs at {GOING_PUBLIC}')


# A PROJECT TESTS ITS OWN CODE. The standards' checks suit any project, so
# only the project's own tests can show that its code does what it should.
# Once a folder where an ecosystem keeps its code holds anything but
# Markdown, a test must exist wherever that ecosystem keeps its tests: any
# file in a test folder at any depth, such as tests/, test/, spec/,
# __tests__/, Swift's Tests/ or Perl's t/; a file its language names as a
# test, such as foo_test.go, FooTest.java, foo.test.ts, foo_spec.rb or
# test_foo.py; or a Rust or Zig file holding unit tests, which those languages
# keep inside the code they test: the one place contents decide. The code
# folders are src/ and packages/, Go's cmd/, internal/ and pkg/, Rust's
# crates/, SwiftPM's Sources/, the lib/ of Ruby, Elixir and Dart, and the
# src/ of a module one level down, such as an Android app's app/src/. Within
# a JVM package path, such as src/main/java/com/example/, a folder name is a
# package name, not a kind of folder. Docs, examples, benchmarks, assets and
# vendored code are not the project's code or tests wherever they sit, and
# nor is anything in a dot folder, so the template's own tests in
# .github/scripts/ never stand in for the project's. Dotfiles are neither
# code nor tests. That a test exists is all this can see: whether the
# test-command runs it, and how much it covers, is for the project's own
# test tool.
CODE_ROOTS = ('src', 'packages', 'lib', 'cmd', 'internal', 'pkg', 'crates', 'Sources')
JVM_SOURCE = {'java', 'kotlin', 'scala', 'groovy'}
NOT_THE_PROJECTS = {'doc', 'docs', 'example', 'examples', 'bench', 'benches', 'benchmark', 'benchmarks',
                    'asset', 'assets', 'vendor', 'third_party', 'third-party', 'node_modules'}
TEST_FOLDER = re.compile(r'^(?:__tests?__|tests?|specs?|t)$|[._-](?:tests?|specs?)$', re.IGNORECASE)
TEST_FILE = re.compile(r'^tests?[._-]|[._-](?:tests?|spec)\.[^.]+$|\.(?:test|spec)\.|(?:Tests?|Spec)\.[^.]+$')
INLINE_TESTS = {'.rs': re.compile(r'#\[(?:cfg\(test\)|test)\]'),
                '.zig': re.compile(r'^\s*test\s*(?:"|\{)', re.MULTILINE)}


def is_project_file(rel: pathlib.PurePosixPath) -> bool:
    """Something a project's code or tests are made of: neither Markdown nor a dotfile, nor in a
    dot folder or a folder of docs, examples, benchmarks, assets or vendored code."""
    folders = rel.parts[:-1]
    above_packages = next((folders[:i] for i, part in enumerate(folders) if part in JVM_SOURCE), folders)
    return (rel.suffix.lower() not in ('.md', '.markdown') and not rel.name.startswith('.')
            and not any(part.startswith('.') for part in folders)
            and not any(part.lower() in NOT_THE_PROJECTS for part in above_packages))


def in_code_root(rel: pathlib.PurePosixPath) -> bool:
    """Under a folder an ecosystem keeps its code in, at the root or as a module's src/."""
    return len(rel.parts) > 1 and (rel.parts[0] in CODE_ROOTS or (len(rel.parts) > 2 and rel.parts[1] == 'src'))


def is_test(rel: pathlib.PurePosixPath) -> bool:
    return bool(TEST_FILE.search(rel.name)) or any(TEST_FOLDER.search(part) for part in rel.parts[:-1])


# A folder of pages, generated output or vendored code is not the project's
# own code, whatever it is called: a docs site's src/pages/, say. Marked so in
# .gitattributes, the way GitHub's language statistics read it, it is out of
# the tests rule too.
NOT_CODE_ATTRIBUTES = ('linguist-documentation', 'linguist-generated', 'linguist-vendored')


def marked_not_code(rels: list[pathlib.PurePosixPath]) -> set[pathlib.PurePosixPath]:
    """The files .gitattributes marks as documentation, generated or vendored. One call for every path."""
    if not rels:
        return set()
    fields = git('check-attr', '--stdin', '-z', *NOT_CODE_ATTRIBUTES,
                 stdin='\0'.join(str(rel) for rel in rels) + '\0').split('\0')
    return {pathlib.PurePosixPath(fields[i]) for i in range(0, len(fields) - 2, 3)
            if fields[i + 2] in ('set', 'true')}


def holds_inline_tests(rel: pathlib.PurePosixPath) -> bool:
    pattern = INLINE_TESTS.get(rel.suffix)
    if pattern is None:
        return False
    try:
        return bool(pattern.search((ROOT / rel).read_text(encoding='utf-8', errors='replace')))
    except OSError:
        return False


def check_tests(tracked: list[pathlib.Path]) -> None:
    files = [pathlib.PurePosixPath(path.relative_to(ROOT).as_posix()) for path in tracked]
    files = [rel for rel in files if is_project_file(rel)]
    code = sorted(rel for rel in files if in_code_root(rel) and not is_test(rel))
    if code:
        marked = marked_not_code(code)
        code = [rel for rel in code if rel not in marked]
    # Names first, so a Rust or Zig file is read only when no name has already answered.
    if code and not any(is_test(rel) for rel in files) and not any(holds_inline_tests(rel) for rel in files):
        report_from_v2(ROOT / code[0], None,
               f'{code[0].parts[0]}/ holds code, but no test of its own was found: add one where the '
               "project's test tool looks, such as a tests/, test/ or spec/ folder or beside the code as "
               'foo_test.go, foo.test.ts or test_foo.py, and run it from the test-command in '
               '.github/workflows/checks.yml. A folder of pages rather than code, such as a docs site\'s '
               'src/, is skipped once .gitattributes marks it linguist-documentation')


# THE OWNER'S HALF OF docs/Prompts.md IS FROZEN IN THE TEMPLATE. The page is
# the template's down to the comment that closes the Golden Path prompts, and
# each generated repository's owner's from that comment to the end. Template
# Sync merges the whole page, so a template edit below that comment would land
# in every owner's own prompts, or conflict with what they wrote there. So
# while .github/TEMPLATE_INIT exists - in the template, and in a copy not yet
# initialised - that half must match the hash below exactly. 🏷️ Cut Release
# runs this script, so a release that changed it is refused. A deliberate
# change is breaking: release it as a new major, and update the hash.
PROMPTS_PAGE = 'docs/Prompts.md'
GOLDEN_PATH_OPENS = '<!-- The Golden Path prompts start here.'
GOLDEN_PATH_CLOSES = '<!-- The Golden Path prompts end here.'
OWNER_HEADING = "## ✍️ This Repository's Prompts"
OWNER_HALF_SHA256 = 'b023afa0077bde9c5eef9327c05c420a4b789bb3cd7a0c7c0c78917ad65623c0'


# The manifest each Dependabot ecosystem reads, by file name, for the menu
# at the end of .github/dependabot.yml, with every ecosystem that can update
# it: a package.json may be Bun's, a Python project may use `uv`, Terraform
# may be OpenTofu's.
MANIFESTS = {
    'package.json': ('npm', 'bun'), 'pyproject.toml': ('pip', 'uv'), 'requirements.txt': ('pip', 'uv'),
    'Pipfile': ('pip',), 'setup.py': ('pip',), 'environment.yml': ('conda',), 'Cargo.toml': ('cargo',),
    'rust-toolchain': ('rust-toolchain',), 'rust-toolchain.toml': ('rust-toolchain',), 'go.mod': ('gomod',),
    'pom.xml': ('maven',), 'build.gradle': ('gradle',), 'build.gradle.kts': ('gradle',),
    'settings.gradle': ('gradle',), 'settings.gradle.kts': ('gradle',), 'build.sbt': ('sbt',),
    'global.json': ('dotnet-sdk',),
    'Gemfile': ('bundler',), 'composer.json': ('composer',), 'Dockerfile': ('docker',),
    'compose.yaml': ('docker-compose',), 'compose.yml': ('docker-compose',),
    'docker-compose.yaml': ('docker-compose',), 'docker-compose.yml': ('docker-compose',),
    'mix.exs': ('mix',), 'pubspec.yaml': ('pub',), 'Package.swift': ('swift',), 'deno.json': ('deno',),
    'deno.jsonc': ('deno',), 'Project.toml': ('julia',), 'vcpkg.json': ('vcpkg',), 'Chart.yaml': ('helm',),
    '.pre-commit-config.yaml': ('pre-commit',), '.gitmodules': ('gitsubmodule',),
}
SUFFIXES = {'.csproj': ('nuget',), '.fsproj': ('nuget',), '.vbproj': ('nuget',), '.tf': ('terraform', 'opentofu')}
# Folders whose manifests are not the project's to update: the template's
# own scripts, which carry a block already, code kept as it was found, and a
# build's output, such as the package.json a bundled action ships in dist/.
NOT_UPDATED = {'.github', 'node_modules', 'vendor', 'third_party', 'fixtures', 'testdata', 'dist', 'build', 'out'}
# A composite action in .github/actions/ pins actions too, and Dependabot reads
# it only when the github-actions block lists its folder.
ACTION_FILES = ('action.yml', 'action.yaml')
# The lock file that says which ecosystem updates a manifest beside it.
LOCKS = {'uv': 'uv.lock', 'bun': 'bun.lock'}


def folders_of(update: dict) -> list[str]:
    """The folders one block of .github/dependabot.yml covers, each as `/path`, globs kept."""
    named = update.get('directories')
    named = named if isinstance(named, list) else [update.get('directory')]
    return ['/' + str(folder).strip('/') for folder in named if isinstance(folder, str)]


def check_dependabot(tracked: list[pathlib.Path]) -> None:
    """Name each manifest no block of .github/dependabot.yml covers, by ecosystem and folder.

    The template enables only the ecosystems it ships, since a block whose
    manifest is missing is a standing error on the Dependabot tab. So a
    project that adds a package.json or a go.mod has to enable its block,
    and list each folder it keeps one in, and nothing else would ever say
    so: those dependencies simply never get a version update. A block covers
    the folders in its `directory` or `directories`, which take globs. A
    warning rather than a failure, because leaving one out can be deliberate.
    """
    import fnmatch

    import yaml  # runner-provided; see the guard in main()

    config = ROOT / '.github/dependabot.yml'
    if not config.is_file():
        return
    try:
        doc = yaml.safe_load(config.read_text(encoding='utf-8')) or {}
    except (yaml.YAMLError, UnicodeDecodeError, ValueError, KeyError, TypeError):
        return  # reported already as invalid YAML, or a value this check cannot build
    updates = doc.get('updates') if isinstance(doc, dict) else None
    covered: dict[str, list[str]] = {}
    for update in updates or []:
        if isinstance(update, dict) and isinstance(update.get('package-ecosystem'), str):
            covered.setdefault(update['package-ecosystem'], []).extend(folders_of(update))
    missing: dict[str, tuple[pathlib.Path, list[str]]] = {}
    names = {path.relative_to(ROOT).as_posix() for path in tracked}
    # Dependabot reads a JavaScript workspace's members from its root, so a
    # block covering `/` covers every package.json in the workspace.
    root_manifest = ROOT / 'package.json'
    workspace = 'pnpm-workspace.yaml' in names or (
        'package.json' in names and '"workspaces"' in root_manifest.read_text(encoding='utf-8', errors='replace'))
    for path in tracked:
        rel = pathlib.PurePosixPath(path.relative_to(ROOT).as_posix())
        composite = rel.name in ACTION_FILES and rel.parts[:2] == ('.github', 'actions')
        if NOT_UPDATED & set(rel.parts[:-1]) and not composite:
            continue
        wanted = ('github-actions',) if composite else SUFFIXES.get(rel.suffix) or MANIFESTS.get(rel.name)
        if not wanted:
            continue
        for ecosystem, lock in LOCKS.items():
            if ecosystem in wanted and (rel.parent / lock).as_posix() in names:
                wanted = (ecosystem, *(other for other in wanted if other != ecosystem))  # its lock, its block
        folder = '/' if rel.parent.as_posix() == '.' else '/' + rel.parent.as_posix()
        if any(fnmatch.fnmatchcase(folder, pattern) for ecosystem in wanted for pattern in covered.get(ecosystem, [])):
            continue
        if workspace and rel.name == 'package.json' and any(
                fnmatch.fnmatchcase('/', pattern) for ecosystem in wanted for pattern in covered.get(ecosystem, [])):
            continue
        _, folders = missing.setdefault(wanted[0], (path, []))
        if folder not in folders:
            folders.append(folder)
    for ecosystem, (path, folders) in missing.items():
        where = (f"`directory: '{folders[0]}'`" if len(folders) == 1
                 else '`directories:` listing ' + ', '.join(f"'{folder}'" for folder in folders))
        if ecosystem == 'github-actions':
            warn(path, 'Dependabot never updates the actions this composite action pins: change the '
                       "`github-actions` block's `directory: '/'` in .github/dependabot.yml to "
                       "`directories: ['/', '/.github/actions/*']`.")
        elif ecosystem in covered:
            warn(path, f'Dependabot never updates this: the `{ecosystem}` block in .github/dependabot.yml '
                       f"covers none of {', '.join(folders)}. Add {'it' if len(folders) == 1 else 'them'} to "
                       'its `directories:`, which takes globs such as `/packages/*`.')
        else:
            warn(path, f'Dependabot never updates this: .github/dependabot.yml has no `{ecosystem}` block. '
                       f'Add one with {where}, as the menu at the end of that file shows.')


def check_prompts_page() -> None:
    page = ROOT / PROMPTS_PAGE
    if not (ROOT / '.github' / 'TEMPLATE_INIT').is_file() or not page.is_file():
        return
    lines = page.read_text(encoding='utf-8').splitlines(keepends=True)

    def found(prefix: str) -> list[int]:
        return [i for i, line in enumerate(lines) if line.startswith(prefix)]

    opens, closes, heading = found(GOLDEN_PATH_OPENS), found(GOLDEN_PATH_CLOSES), found(OWNER_HEADING)
    if len(opens) != 1 or len(closes) != 1 or len(heading) != 1 or not opens[0] < closes[0] < heading[0]:
        report(page, None, 'the Golden Path prompts must sit between one opening and one closing '
                           "comment, with the owner's section after them")
        return
    owner_half = ''.join(lines[closes[0]:]).encode('utf-8')
    if hashlib.sha256(owner_half).hexdigest() != OWNER_HALF_SHA256:
        report(page, closes[0] + 1, "the owner's section changed: from this comment to the end belongs "
                                    "to each generated repository's owner, so the template leaves it as "
                                    'it is; revert it, or release a deliberate change as a new major and '
                                    'update OWNER_HALF_SHA256 in this script')


def main() -> int:
    try:
        import yaml  # noqa: F401
    except ImportError:
        print(
            '::error::PyYAML is not available, so the YAML in this repository '
            'cannot be validated. Install it (pip install pyyaml) or point '
            "`lint-command` at your project's own linter."
        )
        return 1

    try:
        tracked = [p for p in tracked_files() if p.is_file()]
        attrs = attributes(tracked)
    except GitUnavailable as exc:
        print(f'::error::{exc}. Nothing was checked, so treat this run as '
              'unverified rather than clean.')
        return 1

    if not tracked:
        print('::error::git reported no tracked files, so nothing was checked.')
        return 1
    eols = stored_eols()
    charts = {pathlib.PurePosixPath(p.relative_to(ROOT).as_posix()).parent
              for p in tracked if p.name == 'Chart.yaml'}
    files = []
    workflows: dict[pathlib.Path, str] = {}
    unmarked = False

    for path in tracked:
        rel = path.relative_to(ROOT).as_posix()
        mine = attrs.get(rel, {})
        raw = path.read_bytes()
        check_executable(path, raw, mine)
        if not is_text(path, mine, raw):
            continue
        files.append(path)
        posix = pathlib.PurePosixPath(rel)
        if not hand_written(posix, mine):
            continue

        before = len(problems)
        text = read(path, raw)
        if text is None:
            unmarked = True
            continue
        suffix = path.suffix.lower()
        if mine.get('whitespace') != 'unset' and suffix not in NO_LAYOUT_SUFFIXES:
            check_whitespace(path, text, mine.get('eol', 'unspecified'), eols.get(rel, ''))
        if suffix == '.json' or is_jsonc(posix):
            check_json(path, text, is_jsonc(posix) or mine.get(LANGUAGE) == JSONC_LANGUAGE)
        elif suffix in ('.yml', '.yaml') and not is_helm_template(posix, charts):
            check_yaml(path, text)
        # A file that broke a layout or parse rule may be one nobody writes by hand.
        unmarked = unmarked or len(problems) > before
        if not (ROOT / TEMPLATE_INIT).exists():
            check_placeholders(path, text)
        if suffix == '.md':
            check_footer(path, text)
        if suffix in ('.yml', '.yaml'):
            if path.parent.name == 'workflows':
                check_pins(path, text)
            elif path.name in ACTION_FILES and posix.parts[:2] == ('.github', 'actions'):
                check_pins(path, text, report_from_v2)  # held to it after v1 shipped
            if posix.parent.as_posix() == '.github/workflows':
                workflows[path] = text

    check_prompts_page()
    if not (ROOT / TEMPLATE_INIT).exists():
        check_vulnerability_form(tracked)
    check_tests(tracked)
    check_dependabot(tracked)
    check_triggers(workflows)
    check_schedule_literals(workflows)

    counts = {
        'files': len(files),
        'yaml': sum(1 for p in files if p.suffix.lower() in ('.yml', '.yaml')),
        'json': sum(1 for p in files if p.suffix.lower() in ('.json', *JSONC_SUFFIXES)),
    }
    summary = (
        f"{counts['files']} tracked text files checked "
        f"({counts['yaml']} YAML, {counts['json']} JSON)"
    )

    if warnings and not IN_ACTIONS:
        print('\nWarnings, which fail nothing:\n')
        for warning in warnings:
            print(f'  {warning}')
    if problems:
        print(f'\n{summary}. {len(problems)} problem(s):\n')
        for problem in problems:
            print(f'  {problem}')
        if unmarked:
            print(f'\n{MARK_IT}')
        return 1

    print(f'{summary}. No problems.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
