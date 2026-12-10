# Phase 4: pilot instructions and rollout

Status: `dev-lead` is the default agent following an explicit post-verification user decision; `pm-arch` remains selectable. Verification was recorded for source candidate `c8d66fe`; this document is a post-verification metadata change and does not extend that verification.

## Prerequisites

- Use this branch/worktree, not `main`.
- OpenCode `v2.4.4`; select `dev-lead` explicitly (`/agent` in the TUI or `opencode run --agent dev-lead ...`).
- Project `.delivery/` is ignored by Git. Compact contract/decision files may be tracked after review.
- Synthetic data, fixed clocks/timezones and isolated databases only. No production credentials or customer records.
- Gate commands run from this configuration repository with `--root /path/to/project`.
- The gate requires a clean tracked and unignored worktree with no modified or uninitialized submodules.
- Same-user shell/filesystem access can bypass native edit restrictions. The gate is fail-closed for local declarations but is not an authenticated sandbox.

## Start a delivery

In OpenCode, from the target project:

```text
/agent dev-lead
/deliver Implement <small outcome>. Establish acceptance criteria with me first, then proceed through implementation until independent verification.
```

The lead records `.delivery/<id>/contract.md`, `acceptance.json`, `decisions.md`, `progress.md` and `state.json`. Keep scenarios limited to the increment. Material choices require approval; routine implementation choices do not. The contract declares nonempty `protected_inputs` covering the acceptance suite, fixtures, runner/config and public API contract.

Freeze after approval:

```sh
python -m delivery.gate freeze <id> --root /path/to/project --role dev-lead \
  --path tests/acceptance --path tests/fixtures --path e2e/run.py
```

Freeze must include every declared protected input. Later input changes require a higher contract revision, a reason, re-freezing and fresh evidence.

## Run and verify

```sh
python -m delivery.fallback status <id> --root /path/to/project
python -m delivery.operations resume <id> --root /path/to/project
python -m delivery.gate gate <id> --root /path/to/project
```

Use `/delivery-status <id>`, `/resume <id>` and `/evaluate <id>` where native command discovery works; the Python fallback is the tested path. `/delivery-status` is read-only. Resume reconciles Git, lock, evidence and side effects and never replays completed side effects.

Register acceptance output:

```sh
python -m delivery.operations ingest-junit <id> --root /path/to/project \
  --manifest acceptance-manifest.json --report reports/acceptance.xml
```

The manifest identifies the exact candidate, contract revision/digest, evaluator, command, working directory, environment, timestamps, exit code, counts and hashed artifacts. The gate rejects stale candidates, failed or skipped tests, malformed reports, unreconciled side effects, missing independent evaluation/review, untracked runtime files and dirty/unverifiable submodules.

A verified state is not a delivery. `mark-delivered` requires candidate-bound integration evidence and records the actual state (for example `open` or `merged`) without querying the remote provider.

## FK Cēsis pilot — browser increment

Project: `/home/linards/projects/fk-cesis-mms` (Django, pytest-django). Pick one small member/registration UI outcome with observable behavior: a display or validation rule in an existing page, one negative case and one regression.

Adapter mapping to discover and review first:

| Logical operation | Candidate project command |
|---|---|
| setup | `uv sync`; review `README.md` and `.env.example`; synthetic/test settings only |
| migrate/seed | `DJANGO_SECRET_KEY=... uv run python manage.py migrate`; test fixture or management command for synthetic records |
| start | `DJANGO_SECRET_KEY=... uv run python manage.py runserver 127.0.0.1:<unique-port>` |
| unit/integration | `uv run pytest <targeted paths> -q` |
| browser acceptance | project-local Playwright runner; existing Playwright MCP only for exploration, not acceptance evidence |
| lint/types | `uv run ruff check ...`, `uv run mypy ...` |
| stop/reset | stop only the delivery's server/process; remove only synthetic DB/temp files created for the delivery |

Do not use the production `db.sqlite3`, `.env` or live integrations. Use a dedicated synthetic test database and fixed dates relevant to membership/calendar rules. Protect `tests/acceptance/`, fixtures and the browser runner; keep traces/screenshots untracked.

## Pacebase pilot — API/MCP increment

Use the existing Pacebase MCP/API surface, not a browser. Pick one small read-only or synthetic-write public contract with a negative case (for example, validating a date range or rejecting an invalid plan revision). Work against a disposable synthetic athlete/profile or the documented test fixture; never modify the live athlete database.

| Logical operation | Candidate project command |
|---|---|
| setup | existing Pacebase MCP connection; no new service |
| test data | synthetic athlete/profile fixture or disposable database copy |
| API/MCP checks | existing MCP tool calls or HTTP client against the isolated endpoint |
| unit/integration | project-native pytest/CLI runner if a source checkout is used |
| start/stop | manage only the delivery-owned MCP process; do not restart shared services |

Acceptance evidence can be JUnit or structured API/MCP results. Browser tools are `not_applicable`. The contract must state whether the pilot is read-only and forbid live writes.

## Measurement

Record one local JSON/CSV row per delivery: scope and criteria count, accepted criteria, elapsed time, user interventions, repair rounds, first-pass acceptance, escaped defects, recovery success, test duration/flakiness, and token/cost usage when the runtime exposes it. Compare with `pm-arch` on comparable increments; note model and complexity differences. Do not optimize test count as a goal.

## Rollout gates

Before considering `dev-lead` as default:

1. Both pilots complete with a verified candidate and documented residual limitations.
2. Native command, skill and delegation behavior is validated in the running OpenCode version, not just static config.
3. Independent evaluation/review remains separate and evidence-bound.
4. The operational cost of clean/untracked/submodule checks and protected-input declarations is acceptable.
5. Rollback is simple: switch `default_agent` back to `pm-arch`, restore channel pins from the database backup, and reload configuration.

## Cleanup

Remove only delivery-created processes, temp directories, synthetic databases, browser profiles/traces and ignored `.delivery/<id>/evidence` artifacts. Preserve compact contract/decision summaries if the project tracks them. Do not reset unrelated worktrees or delete pre-existing project data.
