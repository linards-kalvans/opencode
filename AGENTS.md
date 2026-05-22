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
