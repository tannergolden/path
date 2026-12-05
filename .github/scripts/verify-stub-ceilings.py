#!/usr/bin/env python3
# fmt: off
# SPDX-FileCopyrightText: 2026 Tanner Golden
# SPDX-License-Identifier: MIT
"""Check every stub's permission ceiling against the workflow it calls,
and every input and named secret it passes.

WHY THIS EXISTS. A caller's `permissions:` block is a CEILING, not a grant:
it caps what the called workflow may request. Ask for less than the callee
declares and the run fails at STARTUP - no job, no step, no log, nothing in
the Actions tab to read. Ask for more and you have handed a workflow scopes
it never said it needed. Passing an input or a secret the callee does not
declare fails the same way, so each `with:` key and each secret a stub names
is held to what the callee declares too; `secrets: inherit` names none.

IT READS TWO REFS, AND THAT IS THE POINT. The stubs pin `@v1`, so the check
resolves them against `v1` - the code that actually runs. But `v1` is a
MOVING tag, so the same commit can pass at one moment and fail at another:
push a stub that uses something newer than the current release and it fails
until the release moves. That is a true failure, but a DIFFERENT one from a
typo, so it is reported differently. The standards default branch is read
purely to tell the two apart:

    missing at v1, missing on the default branch  -> a real mistake
    missing at v1, PRESENT on the default branch  -> waiting on a release

TWO FINDINGS WARN AND FAIL NOTHING. A stub that grants MORE than the
callee asks for starts and runs; it is reported so the grant can be
narrowed, but a release of the standards that narrows a job must not turn
this check red in every repository until each one syncs. And a stub that
🔄 Template Sync could not deliver, because it waits on a token able to
change workflow files (`.github/template-sync.lock` lists it as pending),
is not the owner's to fix by hand: its findings name the token instead.

Run it from the repository root, with the standards checked out at `v1` in
`.standards/` and optionally at its default branch in `.standards-latest/`:

    python3 .github/scripts/verify-stub-ceilings.py
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import sys

try:
    import yaml
except ImportError:  # reported by main(), so the message is the whole output
    yaml = None

HERE = pathlib.Path('.github/workflows')
PINNED = pathlib.Path('.standards/.github/workflows')
LATEST = pathlib.Path('.standards-latest/.github/workflows')
CALL = re.compile(r'tannergolden/standards/\.github/workflows/([\w.-]+\.ya?ml)@(\S+)')
SYNC_LOCK = pathlib.Path('.github/template-sync.lock')


def waiting_on_a_token() -> set:
    """The files 🔄 Template Sync could not deliver, as its lock lists them; none without one."""
    try:
        pending = json.loads(SYNC_LOCK.read_text(encoding='utf-8')).get('pending') or {}
    except (OSError, ValueError, AttributeError):
        return set()
    return set(pending) if isinstance(pending, dict) else set()


def load(path: pathlib.Path):
    return yaml.safe_load(path.read_text(encoding='utf-8')) if path.is_file() else None


# GitHub accepts `permissions: read-all` / `write-all` as shorthand for every
# scope, and `permissions: {}` for none. Both are legal in a callee and
# neither is a mapping, so calling .items() on one used to raise
# AttributeError - a raw traceback here, caused by somebody reformatting a
# workflow in another repository.
#
# Keep this list current with GitHub's own. A scope missing here is invisible
# when a callee says `read-all`, so a stub that correctly declares it is
# reported "wider than declared" - a finding that names a real scope and is
# still wrong.
ALL_SCOPES = (
    'actions', 'attestations', 'checks', 'contents', 'deployments',
    'discussions', 'id-token', 'issues', 'models', 'packages', 'pages',
    'pull-requests', 'repository-projects', 'security-events',
    'statuses',
)


def permissions_of(node):
    perms = (node or {}).get('permissions')
    if perms is None:
        return None                       # inherit; not "declares none"
    if isinstance(perms, str):
        level = perms.replace('-all', '')
        return {} if level == 'none' else {s: level for s in ALL_SCOPES}
    return dict(perms)


def _rank(level: str) -> int:
    """How wide a permission level is. Narrowest to widest.

    An unrecognised level sorts WIDEST on purpose. Demanding a ceiling that
    turns out unnecessary costs a maintainer one puzzled minute; dropping one
    that was needed costs a startup failure with no log to read.
    """
    return {'none': 0, 'read': 1, 'write': 2}.get(level, 3)


def ceiling_of(doc):
    # The union of what the callee's own jobs ask for: the WIDEST level any
    # job asks for wins, so the result does not depend on the order the jobs
    # are declared. Comparing against 'write' alone was not a union - `none`
    # is narrower than `read` but is not 'write', so a job declaring
    # `contents: none` overwrote a `contents: read` from an earlier job and
    # the answer flipped with the job order, which the comment here promised
    # it would not.
    #
    # A job with no block of its own inherits the workflow-level one, which is
    # a legal and common style. Reading only the job blocks made such a callee
    # look like it wanted nothing, and every stub calling it was then reported
    # "wider than declared" - telling the maintainer to remove a ceiling the
    # callee actually needs, which is the startup failure this check exists to
    # prevent.
    # ABSENT and EMPTY are different answers, so the test is `is None` and
    # never truthiness. A job writing `permissions: {}` has declared it wants
    # nothing; `or top` made that fall through to the workflow-level block,
    # so the checker demanded those scopes from every stub calling it - which
    # is advice to GRANT a job privileges it explicitly refused. The stub side
    # below already reads it this way; this side did not.
    top = permissions_of(doc) or {}
    want = {}
    for inner in (doc.get('jobs') or {}).values():
        declared = permissions_of(inner)
        for scope, level in (top if declared is None else declared).items():
            current = want.get(scope)
            if current is None or _rank(level) > _rank(current):
                want[scope] = level
    return want


def _workflow_call(doc) -> dict:
    # A bare `workflow_call:` parses as None, not {}. So does a bare
    # `on: workflow_call` written inline, which makes the outer lookup return
    # a string rather than a mapping.
    on = (doc or {}).get(True) or (doc or {}).get('on') or {}
    if isinstance(on, str):
        on = {on: {}}
    if isinstance(on, list):
        on = {k: {} for k in on}
    return on.get('workflow_call') or {}


def inputs_of(doc):
    return set(_workflow_call(doc).get('inputs') or {})


def secrets_of(doc):
    return set(_workflow_call(doc).get('secrets') or {})


def named_secrets(job) -> set:
    """The secrets a stub job passes by name; none for `secrets: inherit`."""
    passed = job.get('secrets')
    return set(passed) if isinstance(passed, dict) else set()


def main() -> int:
    if yaml is None:
        print(
            '::error::PyYAML is not available, so no stub ceiling could be '
            'checked. Install it (pip install pyyaml) on the runner this job '
            'uses. Nothing was verified, so treat this run as unchecked '
            'rather than clean.'
        )
        return 1

    broken, pending, wider, held, checked = [], [], [], [], 0
    comparable = LATEST.is_dir()
    waiting = waiting_on_a_token()

    # Both extensions, on both sides. GitHub accepts .yaml for a stub and for
    # a reusable workflow alike; globbing only *.yml meant renaming a stub
    # silently dropped it from the check while this job still reported green.
    stubs = sorted(set(HERE.glob('*.yml')) | set(HERE.glob('*.yaml')))

    for f in stubs:
        # One unreadable file must not take the others with it. Unguarded,
        # a malformed stub raised out of the loop: no annotation, no summary,
        # and every stub after it silently unchecked - while the traceback
        # said `in "<unicode string>"` and did not even name the file.
        try:
            doc = yaml.safe_load(f.read_text(encoding='utf-8')) or {}
        except (yaml.YAMLError, OSError, UnicodeDecodeError) as exc:
            broken.append(
                f"{f.name}: could not be read as YAML ({type(exc).__name__}); "
                f"every other stub was still checked.")
            continue

        jobs = doc.get('jobs') if isinstance(doc, dict) else None
        if not isinstance(jobs, dict):
            continue
        # A stub the sync could not deliver is not the owner's to fix by hand.
        if f.as_posix() in waiting:
            fails = []
        else:
            fails = broken

        for job_id, job in jobs.items():
            if not isinstance(job, dict):
                continue
            m = CALL.search(str(job.get('uses', '')))
            if not m:
                continue
            name = m.group(1)
            pinned = load(PINNED / name)
            latest = load(LATEST / name) if comparable else None

            if pinned is None:
                if latest is not None:
                    pending.append(
                        f"{f.name}: job '{job_id}' calls {name}, which exists on the "
                        f"standards default branch but is NOT in the release v1 points "
                        f"at. Cut a release with move-major; this check clears itself "
                        f"on its next run.")
                else:
                    fails.append(
                        f"{f.name}: job '{job_id}' calls {name}, which does not exist in "
                        f"tannergolden/standards at v1 or on its default branch.")
                continue

            checked += 1

            # Passing an input a reusable workflow does not declare is not
            # ignored - it fails the run.
            unknown = sorted(set(job.get('with') or {}) - inputs_of(pinned))
            if unknown:
                nowhere = sorted(set(unknown) - (inputs_of(latest) if latest else set()))
                if latest is not None and not nowhere:
                    pending.append(
                        f"{f.name}: job '{job_id}' passes {unknown}, which {name} accepts "
                        f"on the standards default branch but NOT at v1. Cut a release "
                        f"with move-major; this check clears itself on its next run.")
                else:
                    fails.append(
                        f"{f.name}: job '{job_id}' passes {nowhere or unknown}, which "
                        f"{name} does not accept - the run fails, it is not ignored.")

            # A secret passed by name and not declared fails the run the same
            # way: GitHub refuses it rather than dropping it.
            unknown = sorted(named_secrets(job) - secrets_of(pinned))
            if unknown:
                nowhere = sorted(set(unknown) - (secrets_of(latest) if latest else set()))
                if latest is not None and not nowhere:
                    pending.append(
                        f"{f.name}: job '{job_id}' passes the secret(s) {unknown}, which "
                        f"{name} declares on the standards default branch but NOT at v1. "
                        f"Cut a release with move-major; this check clears itself on its "
                        f"next run.")
                else:
                    fails.append(
                        f"{f.name}: job '{job_id}' passes the secret(s) {nowhere or unknown}, "
                        f"which {name} does not declare - the run fails, it is not ignored.")

            want = ceiling_of(pinned)
            # Same inheritance rule on this side: a stub job with no block of
            # its own is capped by the workflow-level one.
            have = permissions_of(job)
            if have is None:
                have = permissions_of(doc) or {}
            if have != want:
                if latest is not None and have == ceiling_of(latest):
                    pending.append(
                        f"{f.name}: job '{job_id}' declares the ceiling {name} asks for on "
                        f"the standards default branch, not the one at v1 ({want}). Cut a "
                        f"release with move-major; this check clears itself on its next run.")
                else:
                    missing = {k: v for k, v in want.items() if have.get(k) != v}
                    extra = {k: v for k, v in have.items() if k not in want}
                    if missing:
                        detail = [f"missing or too narrow: {missing} (this fails the run at startup)"]
                        if extra:
                            detail.append(f"wider than declared: {extra}")
                        fails.append(
                            f"{f.name}: job '{job_id}' declares {have or '{}'}; "
                            f"{name} asks for {want}. " + '; '.join(detail))
                    else:
                        wider.append(
                            f"{f.name}: job '{job_id}' grants {extra}, which {name} no longer asks "
                            f"for. The run still starts; narrow the grant, or let 🔄 Template Sync "
                            f"bring the stub that does.")
        if fails is not broken and fails:
            held.extend(
                f"{problem} This stub waits on 🔄 Template Sync, which needs a token able to change "
                f"workflow files (BOT_ACCESS_TOKEN, with the workflow scope) to deliver it."
                for problem in fails)

    for problem in broken:
        print(f"::error title=Stub ceiling::{problem}")
    for problem in pending:
        print(f"::error title=Waiting on a release::{problem}")
    for problem in wider:
        print(f"::warning title=Wider than asked::{problem}")
    for problem in held:
        print(f"::warning title=Waiting on a token::{problem}")
    if not comparable:
        print("::warning title=Stub ceiling::Could not read the standards default branch, "
              "so a genuine mistake cannot be told apart from a change awaiting release.")

    verdict = (
        f"{checked} stub(s) checked, {len(broken)} problem(s), "
        f"{len(pending)} waiting on a release."
        + (f" {len(wider) + len(held)} warning(s), which fail nothing." if wider or held else '')
    )
    print("\n" + verdict)

    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as handle:
            handle.write("### 🔬 Stub ceilings\n\n" + verdict + "\n")
            for problem in broken:
                handle.write(f"\n- ❌ {problem}\n")
            for problem in pending:
                handle.write(f"\n- ⏳ {problem}\n")
            for problem in wider + held:
                handle.write(f"\n- ⚠️ {problem}\n")
            if pending and not broken:
                handle.write(
                    "\n> [!NOTE]\n> Nothing here is wrong with the stubs: they use "
                    "standards changes that are merged but not released. Cut a release "
                    "with `move-major`, or run it again once you have.\n")

    return 1 if (broken or pending) else 0


if __name__ == '__main__':
    sys.exit(main())
