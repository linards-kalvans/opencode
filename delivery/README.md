# Local delivery gate

Run from this configuration repository against a project whose `.delivery/ID` is ignored by Git:

```sh
python -m delivery.gate freeze ID --root PROJECT --role dev-lead --path tests/acceptance
python -m delivery.gate gate ID --root PROJECT
python -m delivery.gate mark-delivered ID --root PROJECT --integration 'PR 42' --artifact .delivery/ID/evidence/integration.json --digest sha256:HASH
```

Freeze entire acceptance, fixture and runner directories to detect additions. A replacement lock requires an authorized higher contract revision and a reason; amendment clears active evidence. The gate requires `final_review`, a clean tracked and unignored worktree with no modified or uninitialized submodules for the candidate, the matching branch, base and lock, and candidate-bound evidence. It writes `verified_candidate_commit`, contract digest and timestamp atomically only after all checks pass. A second gate invocation is rejected without changing state. `verified` does not mean `delivered`.

Each state `evidence` ID names a JSON file in `.delivery/ID/evidence/`. All manifests use schema version 1 and contain `evidence_id`, `kind`, `candidate_commit`, `branch`, `contract_revision`, `contract_digest` (SHA-256 of canonical acceptance JSON), `evaluator` with nonempty `identity` and `role` (plus `model` and `session` when available), `command`, `working_directory`, `environment`, `suite`, timezone-aware ISO `started_at` and `finished_at`, `duration_seconds`, integer `exit_code`, `findings`, and nonempty `artifacts` (`path` and `digest`). Paths are project-relative and artifacts must be nonempty files under this delivery's evidence directory, with no symlink components. Findings are objects with `severity` (`blocking` or `non-blocking`) and `description`; blocking findings prevent verification.

A `junit` manifest additionally has `check_kind`, `report` (an artifact path), and integer `counts` for `discovered`, `passed`, `failed`, and `skipped`. The gate parses the XML and compares actual testcases with the counts. Testcase names are selectors and must be unique within a suite across all reports. Criteria refer to exact suite and test IDs; a test can satisfy multiple criteria. Optional contract `required_checks` contains objects with `suite`, `test_id`, and `kind`, matched against passing JUnit evidence and its `check_kind`. Required checks default to none. A `manual` manifest needs `criterion`, `reviewer` matching evaluator identity, `observed_at`, and `observed_result: passed`, plus the common hashed artifact. Manual records do not satisfy machine checks.

A `functional-evaluation` manifest requires `result: passed`, `independent: true`, and evaluator role `functional-evaluator`. A `review` manifest requires the same result and independence and role `code-reviewer`; review is required unless the contract explicitly sets `code_review_required: false`. Both require the common artifact and no blocking findings. Evidence represents declared identities and results; it is not cryptographic proof that a command ran, that a reviewer was independent, or that an artifact is authentic.

The delivery action revalidates the candidate and evidence and requires a hashed JSON artifact with `identifier` matching `--integration`, `candidate_commit`, `type` (`branch`, `commit`, `pr`, or `integration`), and a nonempty `result` describing the actual integration state, such as `open` or `merged`. It records the result without asserting a merge or deployment. It does not query the remote integration provider.

Locks are advisory; the separate trusted digest is local and can be replaced along with all other files by a same-user process. Shell access can bypass ownership and forge roles, evidence, integration records, or state. This is a consistency gate, not a security sandbox or authenticated audit log. Native command and skill discovery and autonomous agent orchestration remain unproven.

## Accounting, resume and ingestion

State schema version 1 now requires versioned hard budgets and a run ID with its completed-slice counter; older state files need an explicit migration. Defaults are 6 slices per run, 3 repair rounds per slice and 2 transient retries per operation. They are limits, not advisory targets. Register each operation before executing a repair or retry, and register each completed slice once. An attempt beyond a limit atomically pauses the delivery with the limit and next action; repeated attempts cannot increment while paused. Start a uniquely named new run for a slice limit, or explicitly revise the applicable configuration after review, then reconcile. Counters do not reset on resume; repair and retry counters are keyed by slice and operation.

```sh
python -m delivery.operations run-start ID --root PROJECT --key RUN_ID
python -m delivery.operations slice ID --root PROJECT --key SLICE_ID
python -m delivery.operations repair ID --root PROJECT --key SLICE_ID
python -m delivery.operations retry ID --root PROJECT --key OPERATION_ID
python -m delivery.operations resume ID --root PROJECT
python -m delivery.fallback status ID --root PROJECT
python -m delivery.operations ingest ID --root PROJECT --manifest MANIFEST.json
python -m delivery.operations ingest-junit ID --root PROJECT --manifest METADATA.json --report REPORT.xml
```

Resume checks delivery path, Git identity and tracked and unignored worktree cleanliness, contract and protected lock, all listed evidence, side effects and counters under the state lock. It preserves state on failure, refuses pending side effects for manual reconciliation, and returns to the recorded phase and action only on success. It never executes that action or replays side effects. Record side effects as a mapping of IDs to objects with `status` of `pending` or `complete` before invoking resume. It requires an established candidate and frozen contract; earlier phases require lead reconciliation. The status command reads only and requires an ID if selection is ambiguous.

For `ingest`, supply a complete version-1 manifest whose artifacts are already present under the delivery evidence directory. `ingest-junit` takes the same metadata, including actual command, workdir, environment, evaluator, timestamps, duration and exit code; it copies the supplied XML report and computes its hash and testcase counts. It does not execute the command or invent metadata. Both validate against the current candidate and locked contract before adding a unique ID to state. Invalid, stale or duplicate input leaves state unchanged. A crash between artifact creation and state replacement can leave an unlisted file; inspect and remove that orphan manually before retrying.

These checks establish local consistency of supplied files and declarations only. They do not authenticate the runner, prove the command was executed, establish reviewer independence, or protect against same-user edits.

## Real local demonstration

See [Phase 3A](../docs/implementation/phase3.md) for the disposable browser and API fixtures, pinned Playwright setup, exact commands, baseline commit, actual subprocess evidence and deliberately blocked gate. The default repository unit suite does not launch a browser; browser acceptance must be run separately. The API suite needs no browser installation.

Contracts must declare a nonempty, unique `protected_inputs` list of safe project-relative paths; freeze must cover every declared input, including runners and fixtures. Directory locks cover their descendants. Every JUnit testcase must pass for verification; malformed structures, suite errors and inconsistent declared totals fail. Evaluation and review require the exact roles `functional-evaluator` and `code-reviewer`. Pending or malformed side effects block verification, delivery and resume. `run-start` only rotates an exhausted slice-budget pause after reconciliation; resume then restores the previous state. Terminal state writes require explicit privileged API use by the gate or delivery recorder, while status is a recorded, unvalidated view.

The gate repeats candidate, contract lock and evidence validation immediately before recording; this narrows but does not eliminate races. Advisory locks coordinate only cooperating writers. Same-user concurrent swaps and direct state or evidence forgery remain outside the trust boundary; this is not a sandbox and declared roles do not authenticate independence.
