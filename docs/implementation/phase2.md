# Phase 2 — partial, verification blocked

The local helper is experimental. It does not mark a candidate verified: `gate`
always exits nonzero after its preliminary checks. Do not use it as an
acceptance or delivery authorization. Run from this configuration repository:

```sh
python -m delivery.gate freeze ID --root /path/to/project --role dev-lead --path tests/acceptance --path fixtures
python -m delivery.gate gate ID --root /path/to/project
```

The `freeze` command records a snapshot and separate digest under the existing
`.delivery/ID` directory. Protect entire directories to detect additions; paths
must exist. A revision increase, authorized index and `--reason` are required
for replacement; amendment clears active evidence. This is a local consistency
check, not authenticated approval or an audit log. The role flag is a declaration,
not an identity check. A same-user process can replace all files or call the
helper with a different role; stronger isolation requires an external trust
boundary. The lock binds base and branch, but not the final candidate.

The preliminary gate checks the authorized index, locked input snapshot, Git
branch/HEAD and tracked cleanliness, JUnit testcase results, and selected
manifest fields. It does not reliably establish report provenance or test
execution, review independence, complete required project checks, manual
acceptance, valid timing, or integration status. Evidence can be forged by a
same-user process. It deliberately refuses the final transition even when those
preliminary checks pass. Generated evidence must be ignored by the target Git
repository; the helper does not configure this.

Still required: authoritative approval and amendment history; candidate-bound
lock and report ingestion; comprehensive structured evidence and independent
review validation; budget enforcement and safe resume; verified/delivered
transitions; comprehensive tests and CLI/status integration. The Phase 1
handoff matrix remains authoritative; no H criterion is promoted by this partial
implementation. Browser, live model and permission demonstrations remain Phase 3;
pilot instructions and rollout remain Phase 4.
