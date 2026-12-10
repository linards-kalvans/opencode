# Delivery harness handoff — incomplete

Branch `feat/dev-lead-harness`, base `5caa5e1`; retained phase-0 fix `68ad6cb`, baseline note `5ba2923`, contract/state primitives `e86e90d`. This is not a functional autonomous delivery harness. No existing agent, model routing, default, plugin, MCP or project was changed. Do not start a pilot until the missing gates and runtime checks are implemented.

The primitives validate some acceptance fields, snapshot explicitly protected project paths, reject symlinks, compare locks, and provide advisory locking, atomic state writes and selected transitions. Their README describes the trust and integration limits. A fresh read-only independent review identified and prompted fixes for symlink ancestors and malformed inputs. Remaining review findings: directory roots must be deliberately included to detect additions; a trusted separate lock digest, amendment governance and report-to-selector validation remain unimplemented.

## Checks executed

- `/home/linards/.opencode/bin/opencode --version`: `opencode v2.4.4`.
- `/home/linards/.opencode/bin/opencode models`: listed `openai/gpt-6.1-terra`, `openai/gpt-6.2-sol`, `opencode-go/deepseek-v4.1-flash`. Model inference and credentials were not tested.
- `opencode debug config --standalone` and `opencode debug agents --standalone`: global configuration and existing agents loaded; worktree configuration was not selected. No delegation, permission-denial or new-registration smoke was performed.
- `python -m json.tool opencode.json`: passed. `git diff --check`: passed.
- `pytest tests/test_agent_setup.py tests/test_delivery_contract.py tests/test_delivery_state.py -q`: 31 passed (25 existing, six new).
- `pytest -q`: 37 passed, six failed. The six failures are the same pre-existing `tests/test_kimaki_healthcheck.py` failures listed in `baseline.md`.
- Browser, API fixture, Playwright, MCP and live model execution: not run. `@playwright/test` could not be resolved locally. A `playwright` executable exists; its presence does not establish a working browser test environment.

## Acceptance matrix

Statuses apply to the complete required criterion, not merely its implemented portion.

| ID | Status | Evidence / remaining work |
|---|---|---|
| H-01 | not_run | Static config unchanged; isolated worktree runtime regression smoke pending. |
| H-02 | failed | New agents and allowlists not implemented. |
| H-03 | not_run | No new roles or representative denied-operation tests. Existing permissions unchanged. |
| H-04 | failed | No approval lifecycle or observed agent behavior. |
| H-05 | failed | Basic index checks exist; runnable selector/manual validation and integrated approval enforcement absent. |
| H-06 | failed | No baseline runner/classification. |
| H-07 | failed | Snapshot tests cover changes, additions, deletion and symlinks within explicitly protected directories; authoritative lock, amendments and Git diff integration absent. |
| H-08 | not_run | Snapshot unit test permits an unrelated developer test; full fixture workflow absent. |
| H-09 | failed | No evidence or candidate validation gate. |
| H-10 | failed | No completion gate or report parsing. |
| H-11 | failed | Verification and delivery transitions deliberately unavailable. |
| H-12 | failed | State primitive preserves counters across a simulated interruption; Git reconciliation and end-to-end resume absent. |
| H-13 | failed | Counters stored but budgets and enforcement absent. |
| H-14 | not_run | Browser and non-browser demonstrations absent. |
| H-15 | not_run | Independent code review performed, but no independent functional evaluator or repair demonstration. |
| H-16 | failed | Existing Superpowers plugin remains floating; pin, injection and discovery compatibility unverified. |
| H-17 | failed | Commands absent. |
| H-18 | failed | Capability classification absent. |
| H-19 | not_run | No demonstration was run. Existing untracked `CODEX-*` files left untouched. |
| H-20 | failed | Baseline and primitive notes exist; complete setup, usage, pilot and troubleshooting documentation absent. |

## Security and next steps

Native edit permissions are not a sandbox: same-user shell processes and the existing filesystem MCP rooted at `/home/linards` can bypass intended ownership restrictions. No claim of tamper-proof isolation is made. Superpowers remains unpinned to preserve existing behavior until compatibility is proven; automatic injection remains unresolved. No model availability beyond listing was verified.

Continue in this worktree: implement and test the trusted lock/amendment lifecycle, candidate and structured-evidence validation, fail-closed gate, budgets and safe resume before connecting agents; then implement agents, adapter, skills and native commands; establish isolated runtime configuration loading and permission/delegation smoke tests; run real browser and CLI fixtures and independent revalidation; pin or safely migrate Superpowers with discovery evidence; finish FK Cēsis and Pacebase pilot instructions. Do not touch those projects for this implementation. Neither pilot has been initialized, so there are no pilot resources to clean up. Preserve the existing default and do not push or merge.
