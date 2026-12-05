#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tanner Golden
# SPDX-License-Identifier: MIT
"""Check the copies this template keeps of what tannergolden/standards decides.

WHY THIS EXISTS. The template repeats three things the standards decide,
because each has to work where it sits:

    commit types  .github/scripts/hooks/commit-msg and .github/commit-template.txt
                  repeat the types the standards' commit gate takes
    labels        the issue and discussion forms, dependabot.yml, release.yml
                  and the stubs name labels the standards write into every
                  repository
    schedules     each stub's cron repeats the slot the standards' Automation
                  Schedules table recommends for it

A copy that drifts fails late and somewhere else: a type the hook refuses and
the gate takes, a form whose label is never applied, two jobs sharing an
hour. Nothing else compares them, because each copy lives in a different
repository from its source.

IT READS TWO REFS, as verify-stub-ceilings.py does and for the same reason.
The copies must match `v1`, the release the stubs run; where one does not,
the standards' default branch tells a mistake from a change that waits on a
release:

    differs at v1, differs on the default branch  -> a real mistake
    differs at v1, MATCHES the default branch     -> waiting on a release

ONLY EVER IN THE TEMPLATE. The copies are the template's: a repository
generated from it is free to choose its own types, labels and hours, so
initialisation deletes this file there and 🔬 Verify Stub Ceilings runs it
only in the template.

Run it from the repository root, with the standards checked out at `v1` in
`.standards/` and optionally at its default branch in `.standards-latest/`:

    python3 .github/scripts/verify-standards-copies.py
"""

from __future__ import annotations

import ast
import pathlib
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover - the workflow installs it
    sys.exit('::error::PyYAML is missing. Run: python -m pip install --require-hashes '
             '--requirement .github/scripts/requirements.txt')

HOOK = '.github/scripts/hooks/commit-msg'
COMMIT_TEMPLATE = '.github/commit-template.txt'
STANDARD_TYPES = '.github/scripts/commit-check.py'
STANDARD_LABELS = 'data/labels.yml'
SCHEDULE_TABLE = 'docs/distribution/automation/Automation-Schedules.md'

# A row of the schedule table: "Daily, 00:00" or "Weekly, Mon 01:00", UTC.
SLOT = re.compile(r'^(?:Daily|Weekly, (?P<day>Sun|Mon|Tue|Wed|Thu|Fri|Sat)),? (?P<hour>\d{2}):(?P<minute>\d{2})$')
DAYS = ('Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat')
# A label a stub hands `gh`, such as `--label automated` or
# `--add-label 'status: stale'`. One read from a variable is not a copy.
GH_LABEL = re.compile(r"""--(?:add-)?label[= ]+(?:'(?P<single>[^']+)'|"(?P<double>[^"]+)"|(?P<bare>[^'"\s;|&)]+))""")


def read(path: pathlib.Path) -> str | None:
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None


def load(path: pathlib.Path):
    text = read(path)
    return yaml.safe_load(text) if text is not None else None


def assigned(text: str, name: str):
    """The constant a module assigns to `name`, read without running it; None when it assigns none."""
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


# --- Commit types ------------------------------------------------------------

def standard_types(standards: pathlib.Path) -> list[str] | None:
    text = read(standards / STANDARD_TYPES)
    value = assigned(text, 'DEFAULT_TYPES') if text is not None else None
    return [t.strip() for t in value.split(',') if t.strip()] if isinstance(value, str) else None


def hook_types(root: pathlib.Path) -> list[str] | None:
    text = read(root / HOOK)
    value = assigned(text, 'TYPES') if text is not None else None
    return list(value) if isinstance(value, (tuple, list)) else None


def template_types(root: pathlib.Path) -> list[str] | None:
    for line in (read(root / COMMIT_TEMPLATE) or '').splitlines():
        if match := re.match(r'^#\s*Types:\s*(?P<types>.+)$', line):
            return match.group('types').split()
    return None


def type_problems(root: pathlib.Path, standards: pathlib.Path) -> list[str]:
    want = standard_types(standards)
    if want is None:
        return [f'The standards hold no DEFAULT_TYPES in {STANDARD_TYPES} to compare the commit types with.']
    problems = []
    for where, have in ((HOOK, hook_types(root)), (COMMIT_TEMPLATE, template_types(root))):
        if have is None:
            problems.append(f'{where} names no commit types where this check looks for them.')
        elif sorted(have) != sorted(want):
            extra, missing = sorted(set(have) - set(want)), sorted(set(want) - set(have))
            problems.append(f'{where} takes commit types the standards do not: '
                            + '; '.join(filter(None, (extra and f'extra {", ".join(extra)}',
                                                      missing and f'missing {", ".join(missing)}'))) + '.')
    return problems


# --- Labels ------------------------------------------------------------------

def standard_labels(standards: pathlib.Path) -> set[str] | None:
    data = load(standards / STANDARD_LABELS)
    if not isinstance(data, list):
        return None
    return {entry['name'] for entry in data if isinstance(entry, dict) and isinstance(entry.get('name'), str)}


def _names(value) -> list[str]:
    """A `labels:` value as GitHub reads one: a list, or one comma-separated string."""
    if isinstance(value, str):
        return [part.strip() for part in value.split(',') if part.strip()]
    return [item for item in value or [] if isinstance(item, str)]


def used_labels(root: pathlib.Path) -> dict[str, set[str]]:
    """Every label the template names, and where."""
    used: dict[str, set[str]] = {}

    def add(names, where: str) -> None:
        for name in _names(names):
            if name != '*':  # release.yml's catch-all, not a label
                used.setdefault(name, set()).add(where)

    for folder in ('ISSUE_TEMPLATE', 'DISCUSSION_TEMPLATE'):
        for path in sorted((root / '.github' / folder).glob('*.y*ml')):
            form = load(path)
            if isinstance(form, dict):
                add(form.get('labels'), path.relative_to(root).as_posix())
    dependabot = load(root / '.github/dependabot.yml')
    for update in (dependabot or {}).get('updates') or []:
        if isinstance(update, dict):
            add(update.get('labels'), '.github/dependabot.yml')
    changelog = (load(root / '.github/release.yml') or {}).get('changelog') or {}
    add((changelog.get('exclude') or {}).get('labels'), '.github/release.yml')
    for category in changelog.get('categories') or []:
        if isinstance(category, dict):
            add(category.get('labels'), '.github/release.yml')
            add((category.get('exclude') or {}).get('labels'), '.github/release.yml')
    for path in sorted((root / '.github/workflows').glob('*.y*ml')):
        for match in GH_LABEL.finditer(read(path) or ''):
            name = match.group('single') or match.group('double') or match.group('bare')
            if '$' not in name:
                add([name], path.relative_to(root).as_posix())
    return used


def label_problems(root: pathlib.Path, standards: pathlib.Path) -> list[str]:
    known = standard_labels(standards)
    if known is None:
        return [f'The standards hold no label list in {STANDARD_LABELS} to compare the labels with.']
    return [f'`{name}` is named in {", ".join(sorted(where))} and is not one of the labels the standards write.'
            for name, where in sorted(used_labels(root).items()) if name not in known]


# --- Schedules ---------------------------------------------------------------

def recommended(standards: pathlib.Path) -> dict[str, str] | None:
    """Each workflow the schedule table gives a slot, and that slot as a cron."""
    text = read(standards / SCHEDULE_TABLE)
    if text is None:
        return None
    slots: dict[str, str] = {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')] if line.startswith('|') else []
        if len(cells) < 2 or not (slot := SLOT.match(cells[1])):
            continue
        named = re.findall(r'`([^`]+\.ya?ml)`', cells[0])
        if named:
            day = slot.group('day')
            slots.setdefault(named[0], f'{int(slot.group("minute"))} {int(slot.group("hour"))} * * '
                                       + (str(DAYS.index(day)) if day else '*'))
    return slots


def scheduled(root: pathlib.Path) -> dict[str, list[str]]:
    """Each workflow here that runs on a schedule, and its crons."""
    crons: dict[str, list[str]] = {}
    for path in sorted((root / '.github/workflows').glob('*.y*ml')):
        doc = load(path)
        triggers = (doc.get('on', doc.get(True)) if isinstance(doc, dict) else None) or {}
        schedule = triggers.get('schedule') if isinstance(triggers, dict) else None
        if schedule:
            crons[path.name] = [' '.join(str(entry.get('cron', '')).split()) for entry in schedule
                                if isinstance(entry, dict)]
    return crons


def schedule_problems(root: pathlib.Path, standards: pathlib.Path) -> list[str]:
    slots = recommended(standards)
    if slots is None:
        return [f'The standards hold no schedule table in {SCHEDULE_TABLE} to compare the crons with.']
    problems = []
    have = scheduled(root)
    for name, crons in sorted(have.items()):
        if name not in slots:
            problems.append(f'.github/workflows/{name} runs on a schedule the standards\' table gives no slot.')
        elif crons != [slots[name]]:
            problems.append(f'.github/workflows/{name} runs at `{", ".join(crons)}`, '
                            f'and the standards\' table gives it `{slots[name]}`.')
    for name in sorted(set(slots) - set(have)):
        if (root / '.github/workflows' / name).is_file():
            problems.append(f'.github/workflows/{name} has no schedule, and the standards\' table gives it '
                            f'`{slots[name]}`.')
    return problems


def problems(root: pathlib.Path, standards: pathlib.Path) -> list[str]:
    return type_problems(root, standards) + label_problems(root, standards) + schedule_problems(root, standards)


def main() -> int:
    root = pathlib.Path.cwd()
    pinned, latest = root / '.standards', root / '.standards-latest'
    if not pinned.is_dir():
        print('::error::The standards are not checked out at .standards/. Check them out at v1 first.')
        return 1
    found = problems(root, pinned)
    if not found:
        print('✅ The template\'s commit types, labels and schedules match the standards at v1.')
        return 0
    later = set(problems(root, latest)) if latest.is_dir() else None
    for problem in found:
        if later is not None and problem not in later:
            print(f'::error title=Waiting on a standards release::{problem} The standards\' default branch '
                  'already matches: cut the release so v1 moves, then run this again.')
        else:
            print(f'::error title=A copy of the standards drifted::{problem}')
    return 1


if __name__ == '__main__':
    sys.exit(main())
