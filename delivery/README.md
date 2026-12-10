# Local delivery gate

Run from this configuration repository against a project whose `.delivery/ID` is ignored by Git:

```sh
python -m delivery.gate freeze ID --root PROJECT --role dev-lead --path tests/acceptance
python -m delivery.gate gate ID --root PROJECT
python -m delivery.gate mark-delivered ID --root PROJECT --integration 'PR 42' --artifact .delivery/ID/evidence/integration.json --digest sha256:HASH
```

Freeze entire acceptance, fixture and runner directories to detect additions. A replacement lock requires an authorized higher contract revision and a reason; amendment clears active evidence. The gate requires `final_review`, a clean tracked candidate, the matching branch, base and lock, and candidate-bound evidence. It writes `verified_candidate_commit`, contract digest and timestamp atomically only after all checks pass. A second gate invocation is rejected without changing state. `verified` does not mean `delivered`.

Each state `evidence` ID names a JSON file in `.delivery/ID/evidence/`. All manifests use schema version 1 and contain `evidence_id`, `kind`, `candidate_commit`, `branch`, `contract_revision`, `contract_digest` (SHA-256 of canonical acceptance JSON), `evaluator` with nonempty `identity` and `role` (plus `model` and `session` when available), `command`, `working_directory`, `environment`, `suite`, timezone-aware ISO `started_at` and `finished_at`, `duration_seconds`, integer `exit_code`, `findings`, and nonempty `artifacts` (`path` and `digest`). Paths are project-relative and artifacts must be nonempty files under this delivery's evidence directory, with no symlink components. Findings are objects with `severity` (`blocking` or `non-blocking`) and `description`; blocking findings prevent verification.

A `junit` manifest additionally has `check_kind`, `report` (an artifact path), and integer `counts` for `discovered`, `passed`, `failed`, and `skipped`. The gate parses the XML and compares actual testcases with the counts. Testcase names are selectors and must be unique within a suite across all reports. Criteria refer to exact suite and test IDs; a test can satisfy multiple criteria. Optional contract `required_checks` contains objects with `suite`, `test_id`, and `kind`, matched against passing JUnit evidence and its `check_kind`. Required checks default to none. A `manual` manifest needs `criterion`, `reviewer` matching evaluator identity, `observed_at`, and `observed_result: passed`, plus the common hashed artifact. Manual records do not satisfy machine checks.

A `functional-evaluation` manifest requires `result: passed`, `independent: true`, and evaluator role `functional-evaluator`. A `review` manifest requires the same result and independence; review is required unless the contract explicitly sets `code_review_required: false`. Both require the common artifact and no blocking findings. Evidence represents declared identities and results; it is not cryptographic proof that a command ran, that a reviewer was independent, or that an artifact is authentic.

The delivery action revalidates the candidate and evidence and requires a hashed JSON artifact with `identifier` matching `--integration`, `candidate_commit`, `type` (`branch`, `commit`, `pr`, or `integration`), and a nonempty `result` describing the actual integration state, such as `open` or `merged`. It records the result without asserting a merge or deployment. It does not query the remote integration provider.

Locks are advisory; the separate trusted digest is local and can be replaced along with all other files by a same-user process. Shell access can bypass ownership and forge roles, evidence, integration records, or state. This is a consistency gate, not a security sandbox or authenticated audit log. Budgets, safe resume reconciliation and native CLI integration remain unfinished; no agent is yet wired to this gate.
