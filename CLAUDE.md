# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

This directory (`/home/linards/.config/opencode/`) is the user's **OpenCode runtime config**, not a typical application repo. It defines a multi-agent workflow plus a local TypeScript plugin that filters MCP tools. Treat changes here as live configuration — they affect every OpenCode session on this machine.

`main.py` and `pyproject.toml` exist only as a uv-managed scratchpad; they are not the substance of the repo.

## Architecture

### Multi-agent workflow (`opencode.json` + `agents/*.md`)

Default OpenCode `build` and `plan` agents are **disabled**. The default primary agent is **`dev-lead`** (acceptance-driven delivery, prompt at `prompts/dev-lead.md`). `pm-arch` remains selectable for architecture planning and coordinated specialist delivery without the mechanical delivery gate. Research has two selectable primary agents: `research-quick` performs focused analysis directly using `openai/gpt-6.1-terra` without delegation; `research-lead` uses `openai/gpt-6.2-sol` to supervise deeper work across configured lower-tier specialists. All three can delegate to their allowed agents. `dev-lead` is configured with `openai/gpt-6.1-terra` and the named acceptance, delivery, evaluator, review, documentation and recovery allowlist. Its completion gate is implemented and verified against the synthetic demo; live pilots and orchestration remain pending.

Delivery subagents are registered only in `agents/`: `acceptance-engineer` owns acceptance tests and fixtures, `delivery-engineer` owns implementation and developer tests, and `functional-evaluator` owns evaluation evidence. Their task permissions deny delegation. Native edit rules are not a sandbox: shell access can bypass them, and project-specific frozen paths require lead governance. The new roles deny filesystem MCP and Trello. See `delivery/ADAPTER.md` and `docs/implementation/phase1.md`.

Existing software subagents (in `agents/`):

- `test-engineer` — writes focused tests when needed; RED phase only for TDD; `opencode-go/deepseek-v4-pro`
- `software-engineer` — implements with simple, tested, or TDD verification; `opencode-go/minimax-m3`
- `code-reviewer` — read-only review, terse `[SEVERITY] file:line — problem. fix.` format
- `docs-writer` — scoped documentation edits; home-directory file access allowed
- `recovery` — invoked by `pm-arch` when a subagent crashes/times out; classifies failure as LOCAL (qwen35 on the `llm` host via Tailscale) vs REMOTE and writes a debug report under `~/.local/share/opencode/log/`

Delegation follows the verification mode: **simple** tasks skip tests, **tested** tasks use focused coverage, and **TDD** uses tests → implementation. Documentation runs only when needed. Plans proceed without additional sign-off; home-directory file access and routine recovery are pre-authorized in `AGENTS.md`. Two-stage review (spec compliance, then quality) after each subagent returns. Max 10 iterations per stage before escalation.

When editing these prompts: the caveman-lite output style and the GPD MCP tool boundary block (see below) are intentional — don't normalize them away.

### GPD MCP filter plugin (`plugin/gpd-mcp-filter/index.ts`)

Registered in `opencode.json` under `plugin`. Three-layer block of `gpd-*` MCP tools for the agents in `TARGET`:

1. Per-agent `"gpd-*": deny` in each agent's frontmatter (config layer)
2. Prompt-level instruction injected via v2 session hooks
3. Fail-closed runtime block in `tool.execute.before` (throws if a target agent calls a `gpd-*` tool)

If you add a new subagent, also add its name to `TARGET` in `plugin/gpd-mcp-filter/index.ts` **and** its test in `plugin/gpd-mcp-filter/index.test.ts`, otherwise the block won't apply.

### MCP servers (`opencode.json`)

- `filesystem` — grants `/home/linards` read/write to MCP. Wide surface; subagent `task: * deny` is the main mitigation. See `SECURITY.md` before narrowing.
- `context7` — remote docs MCP, API key from `opencode.env`.

## Commands

### Plugin (TypeScript, runs under Bun)

```bash
cd plugin && bun test                                  # run all plugin tests
cd plugin && bun test gpd-mcp-filter.test.ts           # single file
```

The plugin is loaded directly from source by OpenCode — no build step. Edits take effect on the next OpenCode session start.

### Python scratchpad

Per global rules: always use `uv`. Do **not** edit `pyproject.toml` directly.

```bash
uv sync                  # install deps (pytest)
uv run pytest            # run tests (none yet — placeholder project)
uv add <pkg>             # add a dep
```

### Validating config changes

```bash
python -m json.tool opencode.json > /dev/null          # JSON syntax check
```

There is no lint/format step configured for this repo.

## Conventions specific to this repo

- **Never commit `opencode.env`, `opencode.json.kimi`, or `opencode.json.openai`** — they hold credentials and per-interface model overrides. They are gitignored. New secret-bearing variants follow the same pattern.
- **`.worktrees/` is gitignored** — branch-specific configs live there during parallel work.
- **Plans and specs** for non-trivial changes go in `docs/superpowers/plans/` and `docs/superpowers/specs/` with `YYYY-MM-DD-<topic>` filenames (see existing examples). `pm-arch` uses the `superpowers:writing-plans` skill to produce these.
- **GPD MCP tool boundary**: when editing any agent prompt under `agents/` or `prompts/pm-arch.md`, keep the explicit "do not mention, recommend, or call `gpd-*` tools" block. It backs up the plugin's runtime block.
- **Caveman-lite output style** in agent prompts is intentional (token economy on local model). Do not rewrite it into full prose. Exceptions are already called out in the prompts themselves (security warnings, task specs to subagents, documentation content).
