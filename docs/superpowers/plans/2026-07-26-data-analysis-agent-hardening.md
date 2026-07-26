# Data-Analysis Agent Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Define enforceable analysis handoffs, constrain specialist writes to their own artifact stages, and regression-test the agent policy.

**Architecture:** The Markdown handoff contract is the single source of truth for specialist responses and Research Lead acceptance. Agent prompts reference that contract, while frontmatter/config enforce static tool boundaries. Setup tests inspect the contract, prompts, and parsed OpenCode JSON so policy drift fails before restart.

**Tech Stack:** Markdown agent prompts, OpenCode JSON/YAML-like frontmatter, Python `pytest`, standard-library `json`, `re`, and `pathlib`.

**Constraint:** User explicitly declined TDD. Apply edits first, then add and run regression tests in the same task; do not add runtime plugins or provider calls.

---

## File structure

| File | Responsibility |
|---|---|
| `docs/agent-contracts/data-analysis-handoff.md` | Normative input/output handoff schema, evidence convention, and blocked-work behavior. |
| `agents/research-lead.md` | Orchestration, contract review, slug, and recovery rules. |
| `agents/data-profiler.md` | Profiling role, stage-local writes, and evidence output. |
| `agents/stats-researcher.md` | Statistical-plan terminology and stage-local evidence. |
| `agents/feature-engineer.md` | Leakage-safe runnable pipeline interface. |
| `agents/model-trainer.md` | Pipeline consumption and structure-aware evaluation. |
| `agents/report-writer.md` | Evidence citations and reports-only writes. |
| `opencode.json` | Research Lead shell permission defaults and delegation policy. |
| `tests/test_agent_setup.py` | Static regression coverage for contract, prompts, and permissions. |

### Task 1: Define canonical handoff contract

**Files:**
- Modify: `docs/agent-contracts/data-analysis-handoff.md`
- Test: `tests/test_agent_setup.py`

- [ ] **Step 1: Replace field-only output description with normative output rules**

Keep the existing required-input list. Replace “Required output fields” and its input-shaped example with:

````markdown
## Output statuses

- `completed`: requested work finished; every required field is populated.
- `blocked`: required input, prior evidence, dataset access, or allowed tooling is
  unavailable. Do not infer findings or fabricate a result.

## Canonical output YAML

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
````

Add a separate blocked YAML example with the same keys, `status: blocked`, an explicit missing-input risk, empty `key_findings`, empty `artifacts`, empty `evidence`, and an actionable next step. State that empty lists are allowed only for fields genuinely inapplicable to that status; no blank scalar values are allowed.

- [ ] **Step 2: Define evidence and citation rules**

Add sections specifying:

```markdown
## Evidence rules

- Every numerical, statistical-test, or trained-model claim references an
  `evidence` item.
- The referenced stage-local evidence artifact records the executed command and
  its unmodified stdout.
- `command` and `stdout_location` identify the exact transcript entry.
- Claims without executed evidence are labeled `proposed`, `expected`, or
  `hypothesis, not measured`.

## Artifact rules

- Artifacts use paths relative to the repository root.
- A specialist writes only below its own stage directory.
- Cross-stage inputs are read-only references.
```

- [ ] **Step 3: Extend static contract test**

Replace `test_handoff_contract_has_required_sections` with a test that checks all previous fields plus `status`, `completed`, `blocked`, `evidence`, `command`, `stdout_location`, and `Canonical output YAML` occur in the contract.

```python
def test_handoff_contract_defines_status_and_evidence() -> None:
    text = read_text(DOC_FILES["handoff"])
    for required_text in [
        "Canonical output YAML",
        "`status`",
        "`completed`",
        "`blocked`",
        "`evidence`",
        "`command`",
        "`stdout_location`",
    ]:
        assert required_text in text
```

- [ ] **Step 4: Run focused contract test**

Run: `pytest tests/test_agent_setup.py -q`

Expected: existing suite passes with the expanded contract assertion.

### Task 2: Align Research Lead prompt and primary-agent permissions

**Files:**
- Modify: `agents/research-lead.md`
- Modify: `opencode.json`
- Modify: `tests/test_agent_setup.py`

- [ ] **Step 1: Make slug and blocked-work behavior explicit**

In Research Lead Phase 0, require a user-confirmed kebab-case slug. If the
directory exists, require explicit confirmation that this is a re-analysis;
otherwise ask for a new slug. Use native directory creation for the five stage
directories.

In delegation briefs, explicitly include prior handoff references and require
the specialist to return `status: blocked` rather than infer missing inputs or
results.

- [ ] **Step 2: Reconcile evidence review with shared contract**

Replace raw-stdout-in-response requirements in Stage 2 and Review principles
with this rule:

```markdown
- Reject numerical, statistical, or model-performance claims that do not cite a
  completed handoff `evidence` entry whose stage-local artifact contains the
  executed command and raw stdout.
```

Keep existing rejection rules for label stripping, leakage, uncited report
claims, and unsupported causal language. State that a blocked handoff is valid
only when it follows the canonical blocked schema and identifies the needed
unblock action.

- [ ] **Step 3: Narrow Research Lead shell default**

In `opencode.json`, replace the `research-lead.permission.bash` object with:

```json
"bash": {
  "*": "ask",
  "git rev-parse *": "allow",
  "git status *": "allow"
}
```

Leave the existing `task` allowlist unchanged. Do not change the user’s
uncommitted model settings for `pm-arch` or `research-lead`.

- [ ] **Step 4: Add Research Lead regression assertions**

Add a test that loads `opencode.json` and asserts the shell default is `ask`,
the two allowed Git preflight patterns are `allow`, all five analysis
specialists plus `recovery` are allowed tasks, and wildcard task delegation is
denied.

- [ ] **Step 5: Run focused setup test**

Run: `pytest tests/test_agent_setup.py -q`

Expected: PASS.

### Task 3: Scope all specialist permissions and common blocked behavior

**Files:**
- Modify: `agents/data-profiler.md`
- Modify: `agents/stats-researcher.md`
- Modify: `agents/feature-engineer.md`
- Modify: `agents/model-trainer.md`
- Modify: `agents/report-writer.md`
- Modify: `tests/test_agent_setup.py`

- [ ] **Step 1: Replace broad edit rules with exact stage paths**

For each specialist, replace the current `edit: "analysis/**": allow` rule
with its matching stage path, followed by `"*": deny`:

```yaml
# data-profiler
edit:
  "analysis/*/profile/**": allow
  "*": deny

# stats-researcher
edit:
  "analysis/*/stats/**": allow
  "*": deny

# feature-engineer
edit:
  "analysis/*/features/**": allow
  "*": deny

# model-trainer
edit:
  "analysis/*/models/**": allow
  "*": deny

# report-writer
edit:
  "analysis/*/reports/**": allow
  "*": deny
```

Remove Report Writer’s `reports/**/*.md`, `*.md`, and `**/*.md` rules.

- [ ] **Step 2: Make selected open-access policy explicit**

For every specialist, add frontmatter permissions after `edit`:

```yaml
read: allow
glob: allow
grep: allow
list: allow
external_directory: allow
```

Preserve existing `python *` allowances for computational specialists and
`bash: deny` for Report Writer. Do not add network tools or task access.

- [ ] **Step 3: Add standard contract failure language to every specialist**

After each Output contract section, add:

```markdown
If a required input, approved dataset access, or required upstream handoff is
missing, emit the canonical `status: blocked` handoff. State what is missing,
do not infer a finding, and name the concrete unblock action.
```

Change each anti-hallucination rule to require evidence items and stage-local
transcripts under the shared contract, rather than raw stdout pasted into the
handoff response.

- [ ] **Step 4: Add static stage-permission tests**

Add a `SPECIALIST_STAGE_PATHS` mapping and a test using raw agent text:

```python
SPECIALIST_STAGE_PATHS = {
    "data-profiler": '"analysis/*/profile/**": allow',
    "stats-researcher": '"analysis/*/stats/**": allow',
    "feature-engineer": '"analysis/*/features/**": allow',
    "model-trainer": '"analysis/*/models/**": allow',
    "report-writer": '"analysis/*/reports/**": allow',
}


def test_specialists_have_stage_only_edit_permissions() -> None:
    for agent_name, stage_rule in SPECIALIST_STAGE_PATHS.items():
        text = read_text(AGENT_FILES[agent_name])
        assert stage_rule in text
        assert '"analysis/**": allow' not in text
        assert '"*": deny' in text
```

Add a Report Writer assertion that `"**/*.md": allow` and `"*.md": allow`
are absent. Add a common-prompt test for `status: blocked`, `evidence`, and
the stage-local artifact wording.

- [ ] **Step 5: Run focused setup test**

Run: `pytest tests/test_agent_setup.py -q`

Expected: PASS.

### Task 4: Add specialist-specific workflow guards

**Files:**
- Modify: `agents/stats-researcher.md`
- Modify: `agents/feature-engineer.md`
- Modify: `agents/model-trainer.md`
- Modify: `agents/report-writer.md`
- Modify: `tests/test_agent_setup.py`

- [ ] **Step 1: Correct statistical-plan terminology**

Replace “pre-register confirmatory tests” with “lock the analysis plan before
execution.” Require hypothesis, test statistic, decision rule, and
multiple-comparison handling before execution. Permit “pre-registered” only
when external timestamped approval or registration is provided.

- [ ] **Step 2: Define pipeline handoff artifact**

In Feature Engineer, require a stage-local pipeline interface artifact that
lists:

```markdown
- pipeline file and callable/load path;
- raw feature columns and target column;
- classification, regression, or ranking task type;
- split and group/time constraints;
- fit-on-train and transform-on-validation/test safeguards; and
- exact command used by Model Trainer to load or invoke it.
```

In Model Trainer inputs, require this interface and state that it must not
recreate preprocessing outside the provided pipeline without returning blocked
status and requesting a revised interface.

- [ ] **Step 3: Make trainer evaluation conditional on structure**

Replace unconditional cross-validation mean ± std wording with:

```markdown
- For valid random or stratified cross-validation, report fold distribution
  (mean ± std) and fold count.
- For temporal, grouped, or repeated-measure data, use a declared appropriate
  held-out, temporal, grouped, or repeated grouped strategy; report the
  resulting evaluation without claiming random-CV generalization.
```

- [ ] **Step 4: Limit report citations to evidence claims**

Replace Report Writer’s “every factual statement” rule with an evidence-claim
rule. Require numerical, comparative, inferred, and result claims to cite a
prior agent handoff field and its evidence item. Allow task-goal, scope, and
audience statements when cited to `(research-lead.requirements)`.

- [ ] **Step 5: Add prompt-invariant tests**

Add tests checking the precise terms:

```python
def test_stats_uses_locked_plan_not_same_session_preregistration() -> None:
    text = read_text(AGENT_FILES["stats-researcher"])
    assert "lock the analysis plan before execution" in text
    assert "external timestamped approval" in text


def test_feature_and_model_prompts_define_pipeline_handoff() -> None:
    assert "pipeline interface artifact" in read_text(AGENT_FILES["feature-engineer"])
    assert "must not recreate preprocessing" in read_text(AGENT_FILES["model-trainer"])
```

Add an equivalent test for structure-aware trainer evaluation and
`(research-lead.requirements)` in Report Writer.

- [ ] **Step 6: Run focused setup test**

Run: `pytest tests/test_agent_setup.py -q`

Expected: PASS.

### Task 5: Validate complete configuration change

**Files:**
- Verify: all files above

- [ ] **Step 1: Inspect intended diff and whitespace**

Run: `git diff --check && git diff -- docs/agent-contracts/data-analysis-handoff.md agents/ opencode.json tests/test_agent_setup.py`

Expected: no whitespace errors; only contract, six prompts, configuration, and
test changes appear.

- [ ] **Step 2: Run regression suite**

Run: `pytest tests/test_agent_setup.py -q`

Expected: all tests pass.

- [ ] **Step 3: Validate JSON syntax**

Run: `python -m json.tool opencode.json >/dev/null`

Expected: exit code 0 and no output.

- [ ] **Step 4: Record restart requirement**

State in completion notes: quit and restart OpenCode. Agent prompts and config
load only at startup.
