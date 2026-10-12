# Example Prompts

## research-quick
Select primary agent `research-quick` (Tab in the TUI, or `opencode --agent research-quick`).
"Quickly profile `data/churn.parquet` and identify the three most useful findings.
Keep this to one agent, include executed evidence, and skip modeling unless needed."

## research-lead
Select primary agent `research-lead` for deep research (Tab in the TUI, or `opencode --agent research-lead`).
"Analyze customer churn dataset in `data/churn.parquet`. Produce EDA findings, hypothesis plan, feature ideas, baseline models, and executive summary. Keep to pandas, DuckDB, scikit-learn. Delegate to configured lower-tier specialists, verify evidence at each milestone, and keep me updated on findings, uncertainty, and direction."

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
