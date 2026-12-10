# Phase 3A: local delivery demonstrations

The disposable synthetic fixture exercises actual localhost HTTP and Chromium, not screenshots as a substitute for execution. It does not establish independent functional evaluation, autonomous orchestration, runtime permissions or a verified delivery. No pilot was started.

## Setup and execution

From the repository root, install the pinned dev dependencies with `uv sync --group dev` using Python 3.13 or newer. This environment's pre-existing 3.13 interpreter was unavailable and the offline cache lacked Playwright; `uv add --dev 'playwright==1.59.0' --python /home/linards/.local/bin/python3.14` installed the project-local dependency. Acceptance runs need no network. Playwright's default revision 1217 headless shell was absent here; the existing 1243 Chromium executable was launched successfully with the 1.59.0 driver. An explicit cached path is needed in this environment:

```sh
export DEMO_BROWSER_PATH=/home/linards/.cache/ms-playwright/chromium-1243/chrome-linux64/chrome
.venv/bin/python examples/delivery-demo/run_demo.py
.venv/bin/python examples/delivery-demo/acceptance/run_suite.py browser --report examples/delivery-demo/.artifacts/browser.xml
.venv/bin/python examples/delivery-demo/acceptance/run_suite.py api --report examples/delivery-demo/.artifacts/api.xml
```

If the compatible browser is elsewhere, set `DEMO_BROWSER_PATH` accordingly; without it Playwright selects its own installed revision. A launch failure is blocked, not behavioral red. Browser failure screenshots and Playwright traces, JUnit, JSON and manifests are synthetic and ignored in `.artifacts/`. The API command imports no Playwright and can also run with `python3` alone.

Baseline commit `8944fa5` contains the acceptance tests and missing validation/duplicate behavior. `run_demo.py` extracts that commit's app via `git show` into a temporary copy, executes both real suites, checks the exact failure IDs and reasons, then restores the candidate. A shallow clone must contain that commit. The candidate uses an injected clock with leap-day and next-day coverage. Names and dates are synthetic. JUnit case names map exactly to `acceptance/index.json`; `acceptance/`, `fixtures/`, the API contract, and runner are locked. The demonstration uses a disposable Git repository and invokes the real `freeze_lock`, `locked_inputs`, `junit`, and `gate` functions. It rejects and restores a test change, executes and restores a candidate defect, checks unavailable Chromium and missing/empty reports, and leaves the gate in `final_review` because independent functional evaluation and code review are missing. XML and metadata are generated from subprocess execution; the local helper cannot authenticate their provenance or evaluator independence. Saved temporary-path metadata is for inspection, not reusable as candidate evidence after the temporary project is removed.

## 3B and 4

A fresh-context functional evaluator must run independently against the committed candidate, inspect the protected contract and actual results, record candidate-bound evidence and perform a real repair/re-evaluation if a defect is found; obtain genuine independent review before attempting a positive gate. Complete runtime permission and delegation checks, native discovery, orchestration, Superpowers compatibility, and remaining harness criteria before any Phase 4 pilot. FK Cēsis and Pacebase were not touched.

## Observed Phase 3A run

With Playwright 1.59.0 and cached Chrome for Testing 153.0.8010.12 (revision 1243), the baseline browser run had 2 passed and 2 failed (empty and duplicate); baseline API had 1 passed and 2 failed for the same missing behaviors. Candidate browser had 4 passed and candidate API 3 passed. The deliberately broken candidate produced 1 API pass and 2 failures; restoration returned 3 passes. An invalid executable produced four launch errors and was classified blocked; no browser test passed. Missing and zero-case XML were blocked. The final gate rejected missing independent evaluator and review evidence and remained in `final_review`.

Repository verification: `.venv/bin/python -m pytest tests/test_delivery_demo.py tests/test_agent_setup.py -q` returned 29 passed. `.venv/bin/python -m pytest -q` returned 81 passed and six pre-existing `tests/test_kimaki_healthcheck.py` failures (four missing `urlopen` monkeypatch targets and two restart call-count assertions). `python3 -m json.tool opencode.json` and `git diff --check` passed. Browser acceptance is intentionally separate from the default unit suite; it is not silently counted as a unit-suite pass or skip.

Contract revision 2 declares the runner, acceptance suite, fixtures and API contract as protected inputs. All earlier candidate evidence, including the failed review and evaluator evidence, is historical and stale for the repaired candidate; fresh independent evaluation and review are required. The helper is not a sandbox and cannot prevent same-user concurrent swaps or forgery; candidate identity also rejects unignored untracked files and modified or uninitialized submodules.
