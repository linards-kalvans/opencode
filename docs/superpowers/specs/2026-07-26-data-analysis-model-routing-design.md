# Data-Analysis Model Routing Design

## Goal

Preserve OpenAI Plus capacity for the research-lead while routing specialist
work to the local Qwen server or OpenCode Go.

## Routing

| Agent | Model | Purpose |
|---|---|---|
| research-lead | `openai/gpt-5.6` | Requirements, delegation, integrity review, synthesis. |
| data-profiler | `llamapcpp/qwen35-a3b` | Executable EDA grounded in command output. |
| stats-researcher | `opencode-go/glm-5.2` | Statistical-design and inference judgment. |
| feature-engineer | `opencode-go/kimi-k2.7-code` | Leakage-safe pipeline implementation. |
| model-trainer | `opencode-go/kimi-k2.7-code` | Validation-aware classical ML code and evaluation. |
| report-writer | `opencode-go/qwen3.7-plus` | Evidence-bound report synthesis. |

## Scope

Change only the `model` frontmatter field in each specialist agent file. Do
not alter prompts, permissions, sampling settings, or the existing
uncommitted configuration changes.

## Validation

Validate `opencode.json` remains valid JSON. Confirm each agent frontmatter
contains the selected model ID. OpenCode must be restarted after configuration
file changes for routing to take effect.
