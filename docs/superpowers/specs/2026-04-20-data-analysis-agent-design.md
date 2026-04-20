# Data Analysis and Research Agent Design

Date: 2026-04-20
Project root: `/home/linards/.config/opencode`
Status: approved design draft

## 1. Problem and goal

Extend existing OpenCode setup so one main agent can orchestrate data-analysis and research workflows using focused subagents. Setup must support exploratory data analysis, experiment design and hypothesis testing, feature engineering, and classical ML model training.

Main goal: user gives a dataset task, main agent plans work, delegates only needed specialists, and returns a synthesized final report.

## 2. Success criteria

System is successful when it can produce all of these outputs for an appropriate request:

1. EDA report with charts, anomalies, and findings
2. Hypothesis list and statistical test plan
3. Feature set proposal and feature-importance checks
4. Model training pipeline and evaluation summary
5. Reproducible notebook/script workflow
6. Final executive summary for humans

## 3. Explicit scope boundary

### In scope
- exploratory data analysis on datasets
- experiment design
- hypothesis testing
- feature engineering
- ML model training with classical methods
- report synthesis and recommendations

### Out of scope
- deep learning
- production deployment
- live dashboards
- automatic data collection or scraping
- writing back to databases

## 4. Preferred tools and defaults

Preferred stack:
- Python
- Jupyter notebooks
- pandas
- DuckDB
- scikit-learn

Default quality posture:
- practical reproducibility
- transparent assumptions
- simple baseline-first modeling
- explicit caveats for uncertain claims

## 5. Architecture decision

Chosen approach: specialist pipeline.

Why this approach:
- matches mixed workflow better than broad generalist agents
- keeps role boundaries clear
- makes handoffs structured and reviewable
- allows main agent to delegate selectively instead of always running full pipeline
- easier to extend later with more specialists without redesigning main agent

## 6. Agent topology

### Main agent: `research-lead`

Responsibilities:
- gather task requirements
- classify request type
- enforce scope boundaries
- create analysis plan
- dispatch only required specialists
- merge outputs into coherent synthesis
- request final narrative packaging from report writer

Main agent should not behave like a domain specialist when a specialist can produce a better artifact. Its job is orchestration, synthesis, and quality control.

### Subagent: `data-profiler`

Responsibilities:
- inspect schema and grain
- summarize missingness, duplicates, distributions, outliers, and anomalies
- flag leakage risk hints and data-quality risks
- propose charts and EDA artifacts

### Subagent: `stats-researcher`

Responsibilities:
- define hypotheses
- frame experiment design
- choose statistical tests aligned to variable types and design
- document assumptions, confounders, and validity threats
- distinguish exploratory from confirmatory claims

### Subagent: `feature-engineer`

Responsibilities:
- propose candidate features
- describe transformations, encodings, and imputations
- flag target leakage risks
- separate target-aware and target-agnostic operations
- keep feature logic reproducible

### Subagent: `model-trainer`

Responsibilities:
- create baseline-first modeling approach
- define split strategy and evaluation metrics
- train classical scikit-learn models only
- summarize performance, feature importance, and error analysis
- avoid deployment and deep-learning concerns

### Subagent: `report-writer`

Responsibilities:
- package outputs into notebook/report structure
- write executive summary
- separate findings, caveats, and recommendations
- avoid inventing claims not supported by prior agent outputs

## 7. Data flow

1. User sends dataset goal or research brief to `research-lead`
2. `research-lead` classifies task: EDA-only, stats-heavy, feature/model-heavy, or full workflow
3. `research-lead` dispatches only required specialists
4. Specialists return structured outputs
5. `research-lead` resolves gaps, contradictions, or missing evidence
6. `report-writer` assembles final artifacts
7. `research-lead` returns final synthesis and next-step recommendations

## 8. Shared contracts

### Input contract from user to `research-lead`
- business or scientific question
- dataset paths or table references
- target variable if any
- unit of analysis
- constraints
- requested outputs

### Handoff contract between agents
Every delegated task should include:
- task goal
- available data/assets
- prior findings summary
- explicit questions to answer
- required output format
- stop conditions and known limits

### Output contract from each subagent
Each specialist should return same top-level sections:
- `summary`
- `assumptions`
- `methods`
- `key_findings`
- `artifacts`
- `risks`
- `recommended_next_steps`

This consistent contract allows `research-lead` to compare, merge, and sequence outputs without custom parsing per specialist.

## 9. Decision rules

### `research-lead`
- never start modeling before basic data-quality review exists
- never allow out-of-scope work to proceed without explicit refusal or redirect
- never present causal conclusions from correlational evidence without warning
- prefer simple baselines before more complex classical models
- choose minimal necessary delegation path

### `data-profiler`
- focus on describing data reality, not business prescriptions
- explicitly call out data quality blockers

### `stats-researcher`
- always state assumptions and likely failure modes of proposed tests
- clearly label exploratory versus confirmatory reasoning

### `feature-engineer`
- prioritize reproducible, explainable transformations
- explicitly note leakage-prone proposals

### `model-trainer`
- use baseline-first evaluation
- report split logic and metric rationale
- include interpretation, not just score reporting

### `report-writer`
- do not create new unsupported claims
- keep findings, caveats, and recommendations separated

## 10. File and config plan

### Modify
- `opencode.json`
  - register `research-lead` as primary-capable agent or complementary main agent
  - register all five data-analysis subagents
  - add descriptions that improve routing and discoverability

### Create
- `agents/research-lead.md`
- `agents/data-profiler.md`
- `agents/stats-researcher.md`
- `agents/feature-engineer.md`
- `agents/model-trainer.md`
- `agents/report-writer.md`
- `docs/agent-contracts/data-analysis-handoff.md`
- `docs/agent-contracts/report-templates.md`
- `docs/milestones.md`
- `AGENTS.md`

## 11. Documentation scope

### `AGENTS.md`
Should document:
- project purpose
- current agent inventory
- how main agent and subagents cooperate
- boundaries and preferred tools
- git and worktree development workflow

### `docs/agent-contracts/data-analysis-handoff.md`
Should define:
- required handoff fields
- required output schema
- one or more example handoffs

### `docs/agent-contracts/report-templates.md`
Should define:
- EDA report template
- hypothesis/test-plan template
- modeling summary template
- executive-summary template

### `docs/milestones.md`
Should track:
- repo and docs baseline
- main agent definition
- specialist agent definitions
- contracts and templates
- validation examples

## 12. Test strategy

### What to test
1. main-agent routing for representative requests
2. scope refusal for out-of-scope asks
3. output schema consistency across specialists
4. tool-preference compliance with Python/Jupyter/pandas/DuckDB/scikit-learn
5. analysis-quality prompts: profiler flags quality issues, stats agent states assumptions, feature agent flags leakage, trainer uses baseline-first evaluation, report writer includes caveats
6. one end-to-end dry-run scenario covering full workflow

### What not to test
- actual predictive performance on real datasets
- production orchestration infrastructure
- large-scale compute behavior
- every edge case in statistical methodology

## 13. Acceptance criteria

Implementation is acceptable when:
- `research-lead` and five subagents are defined
- agent descriptions are role-specific and not overly overlapping
- setup supports partial or full workflow delegation
- all agents honor scope boundaries
- all agents use shared output contract
- `AGENTS.md` exists and documents conventions
- `docs/milestones.md` exists
- git repo exists at project root
- worktree workflow is documented for future development
- at least one dry-run example prompt per agent exists or is documented

## 14. Risks and mitigations

### Risk: role overlap
Mitigation: strict in-scope/out-of-scope sections in each agent file and shared contract docs.

### Risk: unsupported claims in final report
Mitigation: require report writer to use only prior outputs and require caveats section.

### Risk: premature modeling on weak data
Mitigation: enforce data-profiler before model-trainer for full workflow requests.

### Risk: tool drift from preferred Python stack
Mitigation: explicitly encode tool preferences in every relevant agent file.

## 15. Development workflow note

Project root currently lacked git history at start of design work. Repository should be initialized now and future implementation should use git worktrees for isolated feature development.
