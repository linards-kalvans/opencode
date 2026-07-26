# Data-Analysis Agent Hardening Design

## Goal

Make the data-analysis agent workflow contractually unambiguous, prevent
cross-stage artifact edits, and add regression tests for prompts and
permissions without reducing the approved open data/Python workflow.

## Scope

Modify the shared handoff contract, the Research Lead and five specialist
prompts, Research Lead configuration, and the existing setup tests. Do not add
runtime plugins, provider calls, sample datasets, or new analysis features.

## Shared handoff contract

`docs/agent-contracts/data-analysis-handoff.md` becomes the normative source
for both specialist output and Research Lead review. It will define a canonical
YAML template containing:

- `status`, limited to `completed` or `blocked`;
- the existing summary, assumptions, methods, findings, artifacts, risks, and
  recommended-next-steps fields;
- `evidence`, a list of artifact paths paired with the commands and raw-output
  locations that substantiate numeric or test-result claims;
- nonblank requirements for completed work; and
- blocked-work requirements: missing input/access reason, no inferred result,
  and an actionable next step.

Raw command transcripts belong in stage-local evidence artifacts rather than
the response body. Handoffs must cite those artifacts. Research Lead review
will accept this evidence form and reject uncited numerical claims.

## Agent behavior

Every specialist will use the shared contract, write only in its assigned
stage, and return a blocked handoff when required data, access, or upstream
evidence is missing. Role boundaries remain unchanged.

The stats specialist will call a same-session plan a "locked analysis plan,"
not preregistration, unless it has external timestamped approval. The feature
specialist will publish a runnable pipeline interface covering raw inputs,
target, split constraints, fit/transform safeguards, and invocation. The
trainer will consume that interface and select evaluation to match random,
temporal, or grouped structure. The writer will cite evidence claims, while
permitting task-context statements sourced from the Research Lead.

## Permissions

Specialist edits will be constrained to exactly one stage path:

- profiler: `analysis/*/profile/**`
- stats: `analysis/*/stats/**`
- feature engineer: `analysis/*/features/**`
- model trainer: `analysis/*/models/**`
- report writer: `analysis/*/reports/**`

Report Writer's repository-wide Markdown edit rules will be removed. Selected
policy is open data and Python access: specialists retain `python *` and may
read datasets without an external-directory confirmation. Read/discovery access
will still be explicit for project instructions, contracts, and artifacts.

Research Lead will retain approved delegation but change unrestricted shell
access to an ask-by-default policy with explicit Phase-0 preflight allowances.

## Tests and validation

Extend `tests/test_agent_setup.py` to verify canonical contract sections and
template, evidence and blocked-status rules, each agent's required prompt
invariants, stage-only edit permissions, Report Writer's narrow scope, and
Research Lead's task/shell policy. Existing JSON parsing remains a config
sanity check.

Validation will run focused setup tests, the full existing pytest suite,
`python -m json.tool opencode.json >/dev/null`, and `git diff --check`.

## Non-goals

- Runtime enforcement plugin or custom YAML parser.
- Changes to provider models, global filesystem MCP configuration, or agent
  roles.
- Automated data collection, deep learning, deployment, or live dashboards.
