# Delivery harness handoff — incomplete

Branch `feat/dev-lead-harness`, base `5caa5e1`; retained phase-0 fix `68ad6cb`, baseline note `5ba2923`, contract/state primitives `e86e90d`. Phase 1 adds an opt-in lead, specialists, skills, commands, templates and adapter; see `phase1.md`. This is not a functional autonomous delivery harness. Existing default, agent routing, MCP configuration and unrelated projects remain unchanged. The GPD filter was extended to cover the four new roles. Do not start a pilot until the missing gates and runtime checks are implemented.

The primitives validate some acceptance fields, snapshot explicitly protected project paths, reject symlinks, compare locks, and provide advisory locking, atomic state writes and selected transitions. Their README describes the trust and integration limits. A fresh read-only independent review identified and prompted fixes for symlink ancestors and malformed inputs. Remaining review findings: directory roots must be deliberately included to detect additions; a trusted separate lock digest, amendment governance and report-to-selector validation remain unimplemented.

## Checks executed

- `/home/linards/.opencode/bin/opencode --version`: `opencode v2.4.4`.
- `/home/linards/.opencode/bin/opencode models`: listed `openai/gpt-6.1-terra`, `openai/gpt-6.2-sol`, `opencode-go/deepseek-v4.1-flash`. Model inference and credentials were not tested.
- `opencode debug config --standalone` and `opencode debug agents --standalone`: global configuration and existing agents loaded; worktree configuration was not selected. No delegation, permission-denial or new-registration smoke was performed.
- `python -m json.tool opencode.json`: passed. `git diff --check`: passed.
- `pytest tests/test_agent_setup.py tests/test_delivery_contract.py tests/test_delivery_state.py -q`: 31 passed (25 existing, six new).
- `pytest -q`: 37 passed, six failed. The six failures are the same pre-existing `tests/test_kimaki_healthcheck.py` failures listed in `baseline.md`.
- Browser, API fixture, Playwright, MCP and live model execution: not run. `@playwright/test` could not be resolved locally. A `playwright` executable exists; its presence does not establish a working browser test environment.

## Phase 1 follow-up checks

- `pytest tests/test_agent_setup.py tests/test_delivery_contract.py tests/test_delivery_state.py tests/test_delivery_foundation.py -q`: 36 passed. The first foundation run failed three tests before implementation, as expected. The existing home-access test was narrowed to preserve its assertions for existing roles while allowing new, more restrictive specialists.
- `pytest -q`: 42 passed, the same six pre-existing Kimaki healthcheck failures. `python -m json.tool opencode.json` and `git diff --check`: passed.
- `bun test plugin/gpd-mcp-filter/index.test.ts`: 1 passed, 12 assertions.
- `python tests/runtime_delivery_smoke.py /home/linards/.opencode/bin/opencode`: copied worktree configuration and `pm-arch` default loaded; 13 primary/specialist model and role assignments resolved; all three new specialist task-deny rules present. No actual denied operation was executed. `skill.list` and `command.list` each returned zero entries; native discovery/execution is not proven. The pre-existing `~/.opencode` source also loads.
- A JSON comparison against `68ad6cb:opencode.json` after removing the new `dev-lead` entry passed: all existing config values are unchanged. `jsonschema.Draft202012Validator.check_schema` and validation of the pending acceptance template passed in the current environment.
- `python delivery/fallback.py status` is exercised by a read-only subprocess test; the other fallback actions only format prompts, and no agent session was run.

## Acceptance matrix

Statuses apply to the complete required criterion, not merely its implemented portion.

| ID | Status | Evidence / remaining work |
|---|---|---|
| H-01 | passed | Existing config comparison, agent tests and copied-config runtime smoke cover existing primary and research specialist models. |
| H-02 | blocked | Static allowlist and runtime agent/model registration pass; actual delegation/denial smoke not run. |
| H-03 | blocked | Scoped rules and GPD hook unit test pass; real tool permission precedence and denial remain untested. Shell can bypass ownership. |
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
| H-17 | blocked | Native files bind the lead statically; discovery/execution not proven. Read-only status fallback is tested; other fallback actions format prompts only. |
| H-18 | failed | Capability classification absent. |
| H-19 | not_run | No demonstration was run. Existing untracked `CODEX-*` files left untouched. |
| H-20 | failed | Phase 1 setup and fallback documented; complete gate, pilot and end-to-end troubleshooting instructions remain absent. |

## Security and next steps

Native edit permissions are not a sandbox: same-user shell processes and the existing filesystem MCP rooted at `/home/linards` can bypass intended ownership restrictions. No claim of tamper-proof isolation is made. Superpowers remains unpinned to preserve existing behavior until compatibility is proven; automatic injection remains unresolved. No model availability beyond listing was verified.

Continue in this worktree: implement and test the trusted lock/amendment lifecycle, candidate and structured-evidence validation, fail-closed gate, budgets and safe resume; establish actual permission/delegation and native command/skill discovery smoke tests; run real browser and CLI fixtures and independent revalidation; pin or safely migrate Superpowers with discovery evidence; finish FK Cēsis and Pacebase pilot instructions. Do not touch those projects for this implementation. Neither pilot has been initialized, so there are no pilot resources to clean up. Preserve the existing default and do not push or merge.
