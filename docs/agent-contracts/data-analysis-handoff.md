# Data Analysis Handoff Contract

## Required input fields

- task goal
- dataset paths or table names
- target variable if any
- unit of analysis
- prior findings summary
- explicit questions to answer
- stop conditions and known limits

## Output statuses

- `completed`: requested work finished; every required field is populated.
- `blocked`: required input, prior evidence, dataset access, or allowed tooling
  is unavailable. Do not infer findings or fabricate a result.

## Canonical output YAML

Required fields are `status`, `summary`, `assumptions`, `methods`,
`key_findings`, `artifacts`, `evidence`, `risks`, and
`recommended_next_steps`. Each evidence item contains `claim`, `artifact`,
`command`, and `stdout_location`.

```yaml
status: completed
summary: Concise statement of work completed.
assumptions:
  - Assumption and its impact.
methods:
  - Method actually used.
key_findings:
  - Observed finding; numerical claims cite an evidence item.
artifacts:
  - analysis/<task-slug>/<stage>/artifact.ext
evidence:
  - claim: Numeric or test-result claim supported by this record.
    artifact: analysis/<task-slug>/<stage>/evidence.md
    command: python analysis/<task-slug>/<stage>/run_analysis.py
    stdout_location: analysis/<task-slug>/<stage>/evidence.md#command-1
risks:
  - Limitation or threat to validity.
recommended_next_steps:
  - Concrete next action.
```

## Blocked output YAML

```yaml
status: blocked
summary: Blocked because the required dataset path is unavailable.
assumptions:
  - No findings can be inferred without the dataset.
methods:
  - Reviewed the supplied task brief and required inputs.
key_findings: []
artifacts: []
evidence: []
risks:
  - Dataset access is required before analysis can begin.
recommended_next_steps:
  - Provide the dataset path and read access, then rerun this stage.
```

No scalar value may be blank. Empty lists are allowed only when genuinely
inapplicable to the handoff status; a `blocked` handoff must identify both the
missing requirement and an actionable unblock step.

## Evidence rules

- Every numerical, statistical-test, or trained-model claim references an
  `evidence` item.
- The referenced stage-local evidence artifact records the executed command and
  its unmodified stdout.
- `command` and `stdout_location` identify the exact transcript entry.
- Claims without executed evidence are labeled `proposed`, `expected`, or
  `hypothesis, not measured`.

## Deep-research milestone protocol

When research-lead requests a bounded milestone, complete only that milestone
and return control; do not continue into the next one automatically. Read the
current scope revision and prior accepted artifacts in the brief. Write a
stage-local `checkpoint.md` before substantive work and update it at the
milestone stopping point or blocker. Include the scope revision, assigned
milestone, completed work, executed evidence paths, remaining work, risks, and
recommended next action. Never overwrite prior executed evidence to hide an error.

Return the canonical completed or blocked handoff for the requested milestone.
`status: completed` means that requested slice is complete, not that the entire
stage is finished. Include checkpoint and evidence files in `artifacts`.
When asked for the final stage handoff, consolidate all accepted milestones
for the current scope revision; exclude superseded findings. The lead must
verify it before downstream work consumes the stage.

## Artifact rules

- Artifacts use paths relative to the repository root.
- A specialist writes only below its own stage directory.
- Cross-stage inputs are read-only references.
