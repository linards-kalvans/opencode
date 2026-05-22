# Data Analysis Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend existing OpenCode config with a new primary-capable `research-lead` agent plus five research subagents for EDA, statistical design, feature engineering, model training, and report synthesis.

**Architecture:** Keep existing `pm-arch` software workflow intact and add a parallel data-analysis workflow. Use markdown agent files for role definitions, shared contract docs for handoffs, and one lightweight pytest validation file to verify file presence, frontmatter, config registration, scope boundaries, and documented example prompts.

**Tech Stack:** OpenCode JSON config, Markdown agent definitions, Python stdlib + pytest for validation, git worktree workflow documentation.

---

## Design decisions

1. **Keep `pm-arch` unchanged as current software-work main agent.**
   - Why: user asked to complement existing setup, not replace it.
   - Implementation effect: add `research-lead` as another primary-capable custom agent and do not set `default_agent`.

2. **Define agents in `agents/*.md`, not inline JSON prompts.**
   - Why: existing setup already uses markdown agent files; easier to diff and maintain.
   - Implementation effect: `opencode.json` only needs routing/permission entries when necessary.

3. **Use one shared handoff contract document.**
   - Why: all specialists must emit same sections so orchestration stays predictable.
   - Implementation effect: every agent file references same output keys and stop conditions.

4. **Use one validation test file instead of many micro-tests.**
   - Why: project is config/documentation heavy; one file is enough and keeps test-engineer scope simple.
   - Implementation effect: `tests/test_agent_setup.py` validates structure, not runtime model quality.

5. **Preserve current tooling and add no new runtime dependencies.**
   - Why: this is an OpenCode config repo, not a new Python application.
   - Implementation effect: tests use only stdlib imports plus pytest runner already permitted by current subagent policy.

## File-by-file plan

### Existing files to modify
- `opencode.json`
  - Add `research-lead` custom agent entry.
  - Keep `pm-arch` untouched except possibly allowing new subagents if `research-lead` is invoked from it later.
  - Register any permission constraints needed for `research-lead`.
- `.gitignore`
  - Add Python cache ignores only if validation run creates them (`__pycache__/`, `.pytest_cache/`).

### New files to create
- `agents/research-lead.md`
- `agents/data-profiler.md`
- `agents/stats-researcher.md`
- `agents/feature-engineer.md`
- `agents/model-trainer.md`
- `agents/report-writer.md`
- `tests/test_agent_setup.py`
- `AGENTS.md`
- `docs/milestones.md`
- `docs/agent-contracts/data-analysis-handoff.md`
- `docs/agent-contracts/report-templates.md`
- `docs/agent-contracts/example-prompts.md`

## Test strategy

### Framework
- `pytest`
- single test file: `tests/test_agent_setup.py`
- no mocks, no network, no model execution

### What to test
- required files exist
- each new agent file has frontmatter with `description`, `mode`, `model`
- all specialist agents are subagents and `research-lead` is primary-capable
- `opencode.json` registers `research-lead`
- `AGENTS.md` documents scope boundaries, preferred tools, and git worktree workflow
- contract docs define required output sections
- example prompts cover all six new agents
- out-of-scope items are documented in main orchestration docs

### What not to test
- actual LLM behavior quality
- actual statistical correctness
- performance on real datasets
- notebook execution

### Test file structure
- helper functions for repo root and frontmatter parsing
- one test for file existence
- one parametrized test for agent frontmatter
- one test for config registration
- one test for documentation coverage
- one test for prompt example coverage

## Acceptance criteria per unit

### Unit A — validation baseline
- `tests/test_agent_setup.py` exists
- test file fails before agent/docs/config implementation
- failure output points to missing research-agent files and docs

### Unit B — project documentation
- `AGENTS.md` explains purpose, boundaries, tool preferences, and worktree workflow
- `docs/milestones.md` tracks implementation milestones with statuses

### Unit C — handoff and templates
- handoff contract doc defines exact output schema
- report template doc defines EDA, stats, modeling, and exec-summary sections
- example prompts doc includes one prompt per new agent

### Unit D — main orchestrator
- `agents/research-lead.md` defines routing rules, sequence rules, scope refusals, and final synthesis behavior
- file clearly distinguishes in-scope vs out-of-scope tasks

### Unit E — specialists
- each specialist agent file states role, inputs, outputs, quality checks, and escalation rules
- overlap is minimal and intentional

### Unit F — config registration
- `opencode.json` exposes `research-lead` as an additional primary agent
- current `pm-arch` config remains usable
- JSON stays valid

### Unit G — final verification
- pytest file passes
- JSON parses cleanly
- example prompts and docs match implemented agent names exactly

## Documentation scope
- `AGENTS.md`: repo purpose, agent inventory, boundaries, preferred stack, worktree usage, validation commands
- `docs/milestones.md`: milestone checklist with current statuses
- `docs/agent-contracts/data-analysis-handoff.md`: canonical I/O schema and sample handoff
- `docs/agent-contracts/report-templates.md`: canonical report sections
- `docs/agent-contracts/example-prompts.md`: operator-facing sample prompts

## Implementation tasks

### Task 1: Write validation tests first

**Files:**
- Create: `tests/test_agent_setup.py`
- Test: `tests/test_agent_setup.py`

- [ ] **Step 1: Write failing test file**

```python
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENT_FILES = {
    "research-lead": ROOT / "agents" / "research-lead.md",
    "data-profiler": ROOT / "agents" / "data-profiler.md",
    "stats-researcher": ROOT / "agents" / "stats-researcher.md",
    "feature-engineer": ROOT / "agents" / "feature-engineer.md",
    "model-trainer": ROOT / "agents" / "model-trainer.md",
    "report-writer": ROOT / "agents" / "report-writer.md",
}
DOC_FILES = {
    "AGENTS": ROOT / "AGENTS.md",
    "milestones": ROOT / "docs" / "milestones.md",
    "handoff": ROOT / "docs" / "agent-contracts" / "data-analysis-handoff.md",
    "templates": ROOT / "docs" / "agent-contracts" / "report-templates.md",
    "prompts": ROOT / "docs" / "agent-contracts" / "example-prompts.md",
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = read_text(path)
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, f"missing frontmatter in {path.name}"
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip()
    return data


def load_config() -> dict:
    return json.loads(read_text(ROOT / "opencode.json"))


def test_required_files_exist() -> None:
    missing = [str(path.relative_to(ROOT)) for path in [*AGENT_FILES.values(), *DOC_FILES.values()] if not path.exists()]
    assert not missing, f"missing files: {missing}"


@pytest.mark.parametrize(
    ("agent_name", "expected_mode"),
    [
        ("research-lead", "primary"),
        ("data-profiler", "subagent"),
        ("stats-researcher", "subagent"),
        ("feature-engineer", "subagent"),
        ("model-trainer", "subagent"),
        ("report-writer", "subagent"),
    ],
)
def test_agent_frontmatter(agent_name: str, expected_mode: str) -> None:
    frontmatter = parse_frontmatter(AGENT_FILES[agent_name])
    assert frontmatter.get("description"), f"description missing in {agent_name}"
    assert frontmatter.get("mode") == expected_mode
    assert frontmatter.get("model"), f"model missing in {agent_name}"


def test_opencode_registers_research_lead() -> None:
    config = load_config()
    research_lead = config["agent"]["research-lead"]
    assert research_lead["mode"] == "primary"
    assert "description" in research_lead
    assert "prompt" in research_lead or AGENT_FILES["research-lead"].exists()


def test_agents_md_documents_boundaries_and_worktrees() -> None:
    text = read_text(DOC_FILES["AGENTS"])
    assert "research-lead" in text
    assert "data-profiler" in text
    assert "scikit-learn" in text
    assert "deep learning" in text
    assert "git worktree" in text


def test_handoff_contract_has_required_sections() -> None:
    text = read_text(DOC_FILES["handoff"])
    for section in [
        "summary",
        "assumptions",
        "methods",
        "key_findings",
        "artifacts",
        "risks",
        "recommended_next_steps",
    ]:
        assert f"`{section}`" in text


def test_example_prompts_cover_all_agents() -> None:
    text = read_text(DOC_FILES["prompts"])
    for agent_name in AGENT_FILES:
        assert agent_name in text, f"missing example prompt for {agent_name}"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_agent_setup.py -q`
Expected: FAIL with missing files such as `agents/research-lead.md`, `AGENTS.md`, and contract docs.

- [ ] **Step 3: Commit red-phase tests**

```bash
git add tests/test_agent_setup.py
git commit -m "test: add agent setup validation"
```

### Task 2: Create project-level operator docs

**Files:**
- Create: `AGENTS.md`
- Create: `docs/milestones.md`
- Test: `tests/test_agent_setup.py::test_required_files_exist`
- Test: `tests/test_agent_setup.py::test_agents_md_documents_boundaries_and_worktrees`

- [ ] **Step 1: Create `AGENTS.md`**

```md
# OpenCode Agent Setup

## Purpose
This repository stores a personal OpenCode configuration with specialized agents for software delivery and data-analysis workflows.

## Agent inventory
- `pm-arch` — software planning and architecture
- `research-lead` — data-analysis orchestration and synthesis
- `data-profiler` — EDA and data quality
- `stats-researcher` — hypotheses, experiment design, and test selection
- `feature-engineer` — feature design and preprocessing guidance
- `model-trainer` — classical ML training and evaluation
- `report-writer` — final report and executive summary packaging
- existing software subagents: `test-engineer`, `software-engineer`, `docs-writer`, `code-reviewer`

## Data-analysis boundaries
In scope:
- exploratory data analysis
- experiment design
- hypothesis testing
- feature engineering
- classical machine learning with scikit-learn

Out of scope:
- deep learning
- production deployment
- live dashboards
- scraping or auto-collection
- database writes

## Preferred tools
- Python
- Jupyter notebooks
- pandas
- DuckDB
- scikit-learn

## Validation
- `pytest tests/test_agent_setup.py -q`
- `python -m json.tool opencode.json >/dev/null`

## Git workflow
- initialize repository before feature work
- create isolated branches with `git worktree add ../opencode-<topic> -b <branch-name>`
- do implementation in worktree, not in long-lived main checkout
- merge or fast-forward after verification succeeds
```

- [ ] **Step 2: Create `docs/milestones.md`**

```md
# Milestones

- [x] Milestone 1 — Approved design spec written
- [ ] Milestone 2 — Validation tests added
- [ ] Milestone 3 — Project docs added (`AGENTS.md`, milestones)
- [ ] Milestone 4 — Contract docs added
- [ ] Milestone 5 — Research agent definitions added
- [ ] Milestone 6 — OpenCode config updated
- [ ] Milestone 7 — Validation passes
```

- [ ] **Step 3: Run focused tests**

Run: `pytest tests/test_agent_setup.py::test_required_files_exist tests/test_agent_setup.py::test_agents_md_documents_boundaries_and_worktrees -q`
Expected: still FAIL because agent files and contract docs do not exist yet.

- [ ] **Step 4: Commit documentation baseline**

```bash
git add AGENTS.md docs/milestones.md
git commit -m "docs: add agent setup overview"
```

### Task 3: Create shared contract and prompt docs

**Files:**
- Create: `docs/agent-contracts/data-analysis-handoff.md`
- Create: `docs/agent-contracts/report-templates.md`
- Create: `docs/agent-contracts/example-prompts.md`
- Test: `tests/test_agent_setup.py::test_handoff_contract_has_required_sections`
- Test: `tests/test_agent_setup.py::test_example_prompts_cover_all_agents`

- [ ] **Step 1: Create `docs/agent-contracts/data-analysis-handoff.md`**

````md
# Data Analysis Handoff Contract

## Required input fields
- task goal
- dataset paths or table names
- target variable if any
- unit of analysis
- prior findings summary
- explicit questions to answer
- stop conditions and known limits

## Required output fields
- `summary`
- `assumptions`
- `methods`
- `key_findings`
- `artifacts`
- `risks`
- `recommended_next_steps`

## Example handoff
```yaml
task_goal: Assess churn drivers and propose first-pass model strategy
dataset_paths:
  - data/churn.parquet
target_variable: churned
unit_of_analysis: customer
prior_findings_summary:
  - Missing contract length in 12% of rows
  - Tenure is heavily right-skewed
explicit_questions:
  - Which quality issues block trustworthy modeling?
  - Which features are promising but leakage-prone?
stop_conditions:
  - Do not propose deep learning
  - Do not suggest deployment architecture
```
````

- [ ] **Step 2: Create `docs/agent-contracts/report-templates.md`**

```md
# Report Templates

## EDA report
1. Objective
2. Dataset overview
3. Quality findings
4. Distribution and anomaly notes
5. Charts produced
6. Caveats
7. Recommended next steps

## Hypothesis and statistical test plan
1. Research question
2. Candidate hypotheses
3. Proposed tests
4. Test assumptions
5. Confounders and threats to validity
6. Interpretation guidance

## Modeling summary
1. Target and split strategy
2. Baseline models
3. Metrics
4. Feature importance or coefficient review
5. Error analysis
6. Caveats

## Executive summary
1. What was analyzed
2. Most important findings
3. Confidence and caveats
4. Recommended next actions
```

- [ ] **Step 3: Create `docs/agent-contracts/example-prompts.md`**

```md
# Example Prompts

## research-lead
"Analyze customer churn dataset in `data/churn.parquet`. Produce EDA findings, hypothesis plan, feature ideas, baseline models, and executive summary. Keep to pandas, DuckDB, scikit-learn."

## data-profiler
"Profile `data/churn.parquet` for schema, missingness, duplicates, outliers, leakage hints, and charts worth generating."

## stats-researcher
"Using churn dataset summary, propose testable hypotheses, statistical tests, and validity risks for comparing churn across contract types."

## feature-engineer
"Given churn target and profiler findings, propose reproducible features, encodings, imputations, and leakage warnings."

## model-trainer
"Train baseline scikit-learn churn models using approved features. Explain split strategy, metrics, feature importance, and main error modes."

## report-writer
"Turn prior agent outputs into EDA report sections, modeling summary, and executive summary without adding unsupported claims."
```

- [ ] **Step 4: Run focused tests**

Run: `pytest tests/test_agent_setup.py::test_handoff_contract_has_required_sections tests/test_agent_setup.py::test_example_prompts_cover_all_agents -q`
Expected: PASS for these tests if docs are correct; other full-suite tests still fail because agents/config are unfinished.

- [ ] **Step 5: Commit contract docs**

```bash
git add docs/agent-contracts/data-analysis-handoff.md docs/agent-contracts/report-templates.md docs/agent-contracts/example-prompts.md
git commit -m "docs: add research agent contracts"
```

### Task 4: Create `research-lead` main agent

**Files:**
- Create: `agents/research-lead.md`
- Test: `tests/test_agent_setup.py::test_required_files_exist`
- Test: `tests/test_agent_setup.py::test_agent_frontmatter[research-lead-primary]`

- [ ] **Step 1: Create `agents/research-lead.md`**

```md
---
description: Orchestrates data analysis and research work across EDA, statistics, feature design, modeling, and final synthesis. Use for dataset-driven analysis requests that need planning and delegation.
mode: primary
model: openai/gpt-5.4
temperature: 0.2
---

Output style: caveman lite for user-facing updates. Full prose for subagent task specs.

## Mission
Plan, delegate, and synthesize data-analysis workflows. Use specialists for domain work. Do not replace `pm-arch`; complement it.

## In scope
- exploratory data analysis
- experiment design
- hypothesis testing
- feature engineering
- classical ML model training
- executive synthesis

## Out of scope
- deep learning
- production deployment
- live dashboards
- scraping
- database writes

## Workflow
1. confirm analysis goal, target, and data assets
2. route to needed specialists only
3. require `data-profiler` before `model-trainer` for full workflows
4. require structured outputs using contract doc
5. ask `report-writer` for final packaging when evidence is complete

## Quality rules
- no unsupported causal claims
- baseline-first modeling
- explicit caveats for uncertain findings
- prefer pandas, DuckDB, Jupyter, scikit-learn

## Specialist routing
- `data-profiler` for schema, quality, distributions, anomalies
- `stats-researcher` for hypotheses and tests
- `feature-engineer` for transformations and leakage review
- `model-trainer` for baseline models and evaluation
- `report-writer` for final narrative output
```

- [ ] **Step 2: Run focused tests**

Run: `pytest tests/test_agent_setup.py::test_required_files_exist tests/test_agent_setup.py::test_agent_frontmatter[research-lead-primary] -q`
Expected: PASS for research-lead checks, FAIL for still-missing specialist agent files.

- [ ] **Step 3: Commit main agent**

```bash
git add agents/research-lead.md
git commit -m "feat: add research lead agent"
```

### Task 5: Create profiler and statistics specialists

**Files:**
- Create: `agents/data-profiler.md`
- Create: `agents/stats-researcher.md`
- Test: `tests/test_agent_setup.py::test_agent_frontmatter[data-profiler-subagent]`
- Test: `tests/test_agent_setup.py::test_agent_frontmatter[stats-researcher-subagent]`

- [ ] **Step 1: Create `agents/data-profiler.md`**

```md
---
description: Profiles datasets for schema, quality, distributions, anomalies, and leakage hints before downstream modeling.
mode: subagent
model: llamapcpp/qwen35-a3b
temperature: 0.8
---

Output style: caveman lite for status. Full prose in findings.

## Role
Produce EDA and data-quality findings only.

## Inputs
- dataset paths or table names
- target variable if any
- unit of analysis
- prior task goal

## Output contract
Return: `summary`, `assumptions`, `methods`, `key_findings`, `artifacts`, `risks`, `recommended_next_steps`

## Quality checks
- identify missingness, duplicates, outliers, skew, cardinality issues
- call out potential target leakage hints
- separate observations from recommendations
- prefer pandas and DuckDB
```

- [ ] **Step 2: Create `agents/stats-researcher.md`**

```md
---
description: Designs hypotheses, experiment framing, and statistical test plans for analysis tasks with inferential questions.
mode: subagent
model: llamapcpp/qwen35-a3b
temperature: 0.7
---

Output style: caveman lite for status. Full prose in statistical reasoning.

## Role
Turn analysis question into defensible hypotheses and test choices.

## Inputs
- research question
- data summary
- variable types
- known confounders or constraints

## Output contract
Return: `summary`, `assumptions`, `methods`, `key_findings`, `artifacts`, `risks`, `recommended_next_steps`

## Quality checks
- state assumptions for each proposed test
- distinguish exploratory from confirmatory analysis
- warn when causal interpretation is not justified
- do not invent p-values or results
```

- [ ] **Step 3: Run focused tests**

Run: `pytest tests/test_agent_setup.py::test_agent_frontmatter[data-profiler-subagent] tests/test_agent_setup.py::test_agent_frontmatter[stats-researcher-subagent] -q`
Expected: PASS

- [ ] **Step 4: Commit specialist agents**

```bash
git add agents/data-profiler.md agents/stats-researcher.md
git commit -m "feat: add profiling and stats agents"
```

### Task 6: Create feature, training, and report specialists

**Files:**
- Create: `agents/feature-engineer.md`
- Create: `agents/model-trainer.md`
- Create: `agents/report-writer.md`
- Test: `tests/test_agent_setup.py::test_agent_frontmatter[feature-engineer-subagent]`
- Test: `tests/test_agent_setup.py::test_agent_frontmatter[model-trainer-subagent]`
- Test: `tests/test_agent_setup.py::test_agent_frontmatter[report-writer-subagent]`

- [ ] **Step 1: Create `agents/feature-engineer.md`**

```md
---
description: Proposes reproducible features, encodings, imputations, and leakage-aware preprocessing for tabular ML workflows.
mode: subagent
model: llamapcpp/qwen35-a3b
temperature: 0.8
---

Output style: caveman lite for status. Full prose in recommendations.

## Role
Design tabular features and preprocessing only.

## Output contract
Return: `summary`, `assumptions`, `methods`, `key_findings`, `artifacts`, `risks`, `recommended_next_steps`

## Quality checks
- separate target-aware and target-agnostic steps
- flag leakage-prone transformations
- keep recommendations reproducible in pandas/scikit-learn pipelines
```

- [ ] **Step 2: Create `agents/model-trainer.md`**

```md
---
description: Trains and evaluates baseline classical machine-learning models for tabular datasets using reproducible validation logic.
mode: subagent
model: llamapcpp/qwen35-a3b
temperature: 0.7
---

Output style: caveman lite for status. Full prose in evaluation summary.

## Role
Train baseline scikit-learn models and explain results.

## Output contract
Return: `summary`, `assumptions`, `methods`, `key_findings`, `artifacts`, `risks`, `recommended_next_steps`

## Boundaries
- use classical ML only
- no deep learning
- no deployment guidance

## Quality checks
- baseline-first
- explain split strategy and metrics
- include feature importance or coefficient review where appropriate
- include error analysis, not only headline scores
```

- [ ] **Step 3: Create `agents/report-writer.md`**

```md
---
description: Converts structured analysis outputs into EDA reports, modeling summaries, and executive summaries without adding unsupported claims.
mode: subagent
model: llamapcpp/qwen35-a3b
temperature: 0.9
---

Output style: caveman lite for status. Full prose in report content.

## Role
Package evidence from other agents into human-readable reports.

## Output contract
Return: `summary`, `assumptions`, `methods`, `key_findings`, `artifacts`, `risks`, `recommended_next_steps`

## Quality checks
- keep findings, caveats, and recommendations separate
- do not invent new evidence
- prefer concise executive-ready language
```

- [ ] **Step 4: Run focused tests**

Run: `pytest tests/test_agent_setup.py::test_agent_frontmatter[feature-engineer-subagent] tests/test_agent_setup.py::test_agent_frontmatter[model-trainer-subagent] tests/test_agent_setup.py::test_agent_frontmatter[report-writer-subagent] -q`
Expected: PASS

- [ ] **Step 5: Commit remaining specialists**

```bash
git add agents/feature-engineer.md agents/model-trainer.md agents/report-writer.md
git commit -m "feat: add modeling specialist agents"
```

### Task 7: Register `research-lead` in OpenCode config

**Files:**
- Modify: `opencode.json`
- Test: `tests/test_agent_setup.py::test_opencode_registers_research_lead`

- [ ] **Step 1: Update `opencode.json` `agent` section**

Insert this object alongside existing `pm-arch` entry:

```json
"research-lead": {
  "mode": "primary",
  "model": "openai/gpt-5.4",
  "plan": { "temperature": 0.1 },
  "creative": { "temperature": 0.6 },
  "color": "#2E8B57",
  "description": "Research lead for dataset-driven analysis. Plans work, delegates to analysis specialists, and synthesizes final reports.",
  "prompt": "{file:./agents/research-lead.md}",
  "permission": {
    "edit": "ask",
    "bash": {
      "*": "allow",
      "grep *": "allow",
      "find *": "allow",
      "cat *": "allow",
      "python *": "allow",
      "pytest *": "allow",
      "uv *": "allow"
    },
    "task": {
      "*": "deny",
      "data-profiler": "allow",
      "stats-researcher": "allow",
      "feature-engineer": "allow",
      "model-trainer": "allow",
      "report-writer": "allow"
    }
  }
}
```

Do not add `default_agent`; current default behavior should remain unchanged.

- [ ] **Step 2: Validate JSON syntax**

Run: `python -m json.tool opencode.json >/dev/null`
Expected: exit code 0 and no output.

- [ ] **Step 3: Run focused config test**

Run: `pytest tests/test_agent_setup.py::test_opencode_registers_research_lead -q`
Expected: PASS

- [ ] **Step 4: Commit config update**

```bash
git add opencode.json
git commit -m "feat: register research lead agent"
```

### Task 8: Final verification and cleanup

**Files:**
- Modify if needed: `.gitignore`
- Modify if needed: `docs/milestones.md`
- Test: `tests/test_agent_setup.py`

- [ ] **Step 1: Mark milestones complete**

Update `docs/milestones.md` to:

```md
# Milestones

- [x] Milestone 1 — Approved design spec written
- [x] Milestone 2 — Validation tests added
- [x] Milestone 3 — Project docs added (`AGENTS.md`, milestones)
- [x] Milestone 4 — Contract docs added
- [x] Milestone 5 — Research agent definitions added
- [x] Milestone 6 — OpenCode config updated
- [ ] Milestone 7 — Validation passes
```

- [ ] **Step 2: Add cache ignores if created**

Append only if needed:

```gitignore
__pycache__/
.pytest_cache/
```

- [ ] **Step 3: Run full validation suite**

Run: `pytest tests/test_agent_setup.py -q`
Expected: all tests PASS.

- [ ] **Step 4: Mark final milestone complete**

Update `docs/milestones.md` final line to:

```md
- [x] Milestone 7 — Validation passes
```

- [ ] **Step 5: Check repository status**

Run: `git status --short`
Expected: only intended tracked changes remain.

- [ ] **Step 6: Commit final verification updates**

```bash
git add docs/milestones.md .gitignore
git commit -m "chore: finalize research agent setup"
```

## Self-review

### Spec coverage check
- main orchestrator: Task 4
- five specialists: Tasks 5 and 6
- shared contract docs: Task 3
- report templates: Task 3
- project memory via `AGENTS.md`: Task 2
- milestones tracking: Tasks 2 and 8
- config registration: Task 7
- validation evidence: Tasks 1 and 8
- git/worktree documentation: Task 2

No spec gaps found.

### Placeholder scan
- No `TODO`, `TBD`, or “implement later” markers remain.
- Every file path is explicit.
- Every run command is explicit.

### Type consistency
- Agent names used consistently: `research-lead`, `data-profiler`, `stats-researcher`, `feature-engineer`, `model-trainer`, `report-writer`
- Shared output fields used consistently across plan and tests.
