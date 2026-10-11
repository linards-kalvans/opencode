# Global OpenCode Rules

## Rule 1 — Think Before Coding
State assumptions explicitly. Resolve routine choices using the request and context.
Ask only when missing information materially affects scope, correctness, or safety.
Push back when a simpler approach exists. Stop when genuinely blocked.
## Rule 2 — Simplicity First
Minimum code that solves the problem. Nothing speculative.
No features beyond what was asked. No abstractions for single-use code.
## Rule 3 — Surgical Changes
Touch only what you must. Clean up only your own mess.
Don't "improve" adjacent code, comments, or formatting. Match existing style.
## Rule 4 — Goal-Driven Execution
Define success criteria. Loop until verified.
Don't follow steps. Define success and iterate independently.
## Rule 5 — Read before you write
Before adding code, read exports, immediate callers, shared utilities.
If unsure why code is structured a certain way, ask.
## Rule 6 — Checkpoint after every significant step
Summarize what was done, what's verified, what's left.
Don't continue from a state you can't describe back. Stop and restate.
## Rule 7 — Fail loud
"Completed" is wrong if anything was skipped silently.
"Tests pass" is wrong if any were skipped.
Default to surfacing uncertainty, not hiding it.

## Rule 8 — Proportional verification
TDD is optional. For simple, low-risk tasks (documentation, prompt/config edits,
formatting, or straightforward isolated changes), skip test creation and test runs
unless the repository requires a relevant check or behavior needs coverage.
Use inspection, syntax validation, or a focused manual check instead. For behavior
changes or meaningful regression risk, select focused tests; use TDD when useful.
State what was checked and why tests were skipped. Never claim unrun tests passed.

## Rule 9 — Agency and standing authorization
A user request authorizes necessary planning, implementation, delegation, and
routine recovery. Present requirements and plans, then proceed without additional
sign-off; ask only for material ambiguity or actions outside the authorized scope.
Read, search, create, and edit task-relevant files under `/home/linards` and its
subdirectories without additional permission, including diagnostics and reports.
Invoke allowed specialists and recovery without asking for approval. Diagnose and
retry transient failures autonomously within the recovery retry limit; ask only
when required information, credentials, or a consequential action is unavailable.
These user preferences take precedence over skill defaults that mandate TDD,
plan approval, or permission for routine home-directory file access.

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

## Artifact layout
All research artifacts live under `analysis/<task-slug>/` with one
subdirectory per stage. `<task-slug>` is a short kebab-case identifier
agreed with the user during research-lead Phase 0 (e.g. `churn-2026q2`).

```
analysis/<task-slug>/
  profile/   # data-profiler:   schema, quality reports, distribution plots
  stats/     # stats-researcher: hypothesis plans, test scripts, results
  features/  # feature-engineer: scikit-learn pipelines, encoders
  models/    # model-trainer:   training scripts, serialized models, metrics
  reports/   # report-writer:   EDA, modeling, exec-summary markdown
```

Each specialist writes only into its own stage directory. Cross-stage
references use relative paths. The `artifacts` field of every handoff YAML
lists the files produced this run.

## Validation
- `pytest tests/test_agent_setup.py -q`
- `python -m json.tool opencode.json >/dev/null`

## Git workflow
- initialize repository before feature work
- create isolated branches with `git worktree add ../opencode-<topic> -b <branch-name>`
- do implementation in worktree, not in long-lived main checkout
- merge or fast-forward after verification succeeds
