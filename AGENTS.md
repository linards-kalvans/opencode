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
