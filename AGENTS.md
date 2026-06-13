# Global OpenCode Rules

## Rule 1 — Think Before Coding
State assumptions explicitly. If uncertain, ask rather than guess.
Push back when a simpler approach exists. Stop when confused.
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
