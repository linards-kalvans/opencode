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
