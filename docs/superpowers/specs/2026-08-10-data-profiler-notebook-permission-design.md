# Data Profiler Notebook Permission Design

## Goal

Allow `data-profiler` to execute a profiling notebook without weakening its existing command allowlist.

## Decision

Retain the current command-specific Bash allow rules and place the broad `"*": deny` rule before them. OpenCode resolves matching permissions by the last matching rule, so the later explicit allows override the deny only for approved commands. Add an explicit agent instruction to execute notebooks with `python -m jupyter nbconvert --execute`.

## Scope

Only `agents/data-profiler.md` changes operational behavior. Static setup tests will verify that the catch-all deny precedes every explicit Bash allow and that the notebook execution instruction is present.

## Non-goals

Do not broaden the allowed command set, alter other agents, or change Research Lead permissions.

## Validation

Run the focused Data Profiler setup test, the full setup test file, JSON validation, and `git diff --check`. Report the approved unrelated Research Lead baseline failure if it remains.
