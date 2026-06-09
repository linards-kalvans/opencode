# Design: Hide and Block GPD MCP Tools for Custom OpenCode Agents

## Status
Approved in conversation; awaiting user review of written spec before implementation planning.

## Problem
Get Physics Done (GPD) injects MCP-backed tools such as `gpd-conventions`, `gpd-errors`, and related surfaces into OpenCode at runtime. For this workspace, those tools should not be exposed to custom agents or `pm-arch`.

The desired outcome has two parts:
1. Custom agent prompts should not mention or encourage use of GPD MCP tools.
2. Targeted agents should be unable to call GPD MCP tools at runtime.

At the same time, non-GPD MCP tools such as `filesystem` and `context7` must remain available.

## Scope
### In scope
- Global OpenCode configuration under `~/.config/opencode`
- `prompts/pm-arch.md`
- Custom agent definitions in `agents/*.md`
- New local OpenCode plugin code if required for reliable enforcement
- Blocking GPD MCP tools only for:
  - `pm-arch`
  - `software-engineer`
  - `test-engineer`
  - `code-reviewer`
  - `docs-writer`
  - `recovery`

### Out of scope
- Modifying project-local `.opencode` configuration
- Disabling all MCP tools
- Changing model/provider configuration beyond what is needed for filtering
- Editing upstream Get Physics Done source unless config/prompt/plugin-only approach proves impossible
- Refactoring unrelated agent prompts

## Requirements
1. `pm-arch` and all custom agents in `agents/*.md` must have explicit instructions not to mention, recommend, or call GPD MCP tools.
2. GPD MCP tools must be hidden or removed from the tool surface presented to targeted agents.
3. If a blocked GPD MCP tool is somehow still requested, execution must fail closed for targeted agents.
4. Non-GPD MCP tools must remain usable.
5. Solution should prefer config and prompt changes first, but may add local plugin code for reliability.
6. Upstream Get Physics Done package should remain untouched unless no local solution can satisfy the requirements.

## Constraints
- GPD MCP tools are injected by Get Physics Done runtime/plugin behavior, not declared directly in current `opencode.json`.
- OpenCode config is schema-validated strictly; config changes must match schema.
- Config is loaded at startup, so any final change requires restarting OpenCode to take effect.

## Explored Approaches

### Approach 1: Prompt-only cleanup
Edit `prompts/pm-arch.md` and `agents/*.md` to tell agents not to use GPD MCP tools.

**Pros**
- Smallest possible change
- No plugin work

**Cons**
- Not enforceable
- Does not remove tool exposure
- Fails runtime-blocking requirement

**Decision**: Rejected.

### Approach 2: Prompt cleanup plus config permission denies
Add prompt rules and agent permission rules intended to deny `gpd-*` tool names.

**Pros**
- Minimal and declarative
- May work if injected tool names are permission-addressable in the expected way

**Cons**
- Uncertain because GPD tools are injected dynamically
- May not prevent visibility of tool definitions
- May not be sufficient if matching happens on different metadata than expected

**Decision**: Keep as first-line support, but not sufficient as sole enforcement mechanism.

### Approach 3: Prompt cleanup plus local runtime filter plugin
Add explicit prompt rules, optional deny rules in config, and a local OpenCode plugin that filters matching tool definitions for targeted agents and denies execution as a fallback.

**Pros**
- Reliable even when GPD tools are injected dynamically
- Preserves non-GPD MCP tools
- Centralized enforcement logic
- Defense in depth with prompt + permission + runtime layers

**Cons**
- More moving parts than config-only
- Requires understanding exact OpenCode plugin hooks

**Decision**: Recommended and selected.

## Selected Design

### Overview
Use three layers:
1. **Prompt layer** to stop custom agents from mentioning or choosing GPD MCP tools.
2. **Permission/config layer** to add targeted deny rules where OpenCode permission matching can help.
3. **Runtime plugin layer** to reliably remove matching GPD tools from targeted agents and deny execution if a blocked tool still slips through.

### Why this design
Prompt-only control is too weak. Config-only control is likely insufficient because the source of the tools is dynamic runtime injection by Get Physics Done. A local plugin provides reliable control at the point where OpenCode surfaces tools to agents, while still leaving non-GPD MCP tools intact.

## Architecture

### Targeted agents
The solution targets exactly these agents:
- `pm-arch`
- `software-engineer`
- `test-engineer`
- `code-reviewer`
- `docs-writer`
- `recovery`

These names will be treated as explicit allowlist entries for filtering behavior.

### Matching strategy
Primary matching rule:
- Tool name starts with `gpd-`

Secondary matching rule, only if inspection shows it is needed:
- Tool metadata or namespace indicates GPD origin, such as names or fields containing `get-physics-done`, `gpd-conventions`, or `gpd-errors`

The implementation should begin with the narrowest rule that satisfies the requirement. Do not block generic MCP tools by broad category alone.

### Enforcement flow
1. OpenCode loads global config and plugins.
2. For targeted agents, plugin intercepts tool-definition surface.
3. Plugin removes or disables matching `gpd-*` tools before model-facing tool list is finalized.
4. If a blocked tool is still requested, plugin denies execution in `tool.execute.before` or strongest equivalent pre-execution hook.
5. Non-targeted tools remain untouched.

### Failure mode
If a blocked tool is requested by a targeted agent, the system should deny execution with a short message that directs the agent to use native tools or allowed non-GPD MCP tools.

The design should fail closed for matching GPD tools and fail open for non-matching tools.

## File-by-File Design

### `opencode.json`
Modify to:
- preserve existing `$schema`
- preserve existing MCP config for `filesystem` and `context7`
- register new local plugin file
- optionally add explicit permission denies for matching `gpd-*` tools on targeted agents if schema-compatible and meaningful in practice

No unrelated config changes should be introduced.

### `prompts/pm-arch.md`
Add concise instruction that `pm-arch` must not mention, recommend, or call GPD MCP tools, and should use native tools plus allowed non-GPD MCPs instead.

### `agents/software-engineer.md`
Add concise instruction that this agent must not mention, recommend, or call GPD MCP tools.

### `agents/test-engineer.md`
Add same instruction, tailored to test-writing context.

### `agents/code-reviewer.md`
Add same instruction, tailored to read-only review context.

### `agents/docs-writer.md`
Add same instruction, tailored to documentation context.

### `agents/recovery.md`
Add same instruction unless implementation evidence shows recovery needs GPD MCP access. Current design assumes recovery is also blocked for consistency.

### `plugin/gpd-mcp-filter.ts`
Create a local OpenCode plugin with responsibilities:
- determine current agent identity
- if current agent is targeted, identify matching GPD MCP tools
- remove or suppress those tools from tool definitions exposed to model
- deny execution of any blocked GPD tool that still reaches execution hook
- leave non-targeted agents and non-GPD tools unchanged

The plugin should keep matching logic isolated in pure helper functions where possible so behavior is easy to inspect and locally validate.

## API and Hook Assumptions
Implementation must verify local OpenCode plugin API before coding, but target hooks are:
- `tool.definition` for filtering or mutating tool definitions before exposure
- `tool.execute.before` for pre-execution deny fallback
- optional `config` hook only if needed

If exact hook payloads differ, implementation should use the nearest supported pre-model and pre-execution hooks that preserve this design intent.

## Test Strategy

### What to test
1. Targeted agent tool list excludes tools whose name begins with `gpd-`.
2. Targeted agent execution attempt of blocked GPD tool is denied.
3. Targeted agent still retains access to non-GPD MCP tools such as `filesystem` and `context7`.
4. Non-targeted contexts, if any, are unaffected.
5. Prompt files include explicit no-GPD-tool instruction.

### What not to test
- Upstream Get Physics Done plugin internals
- Every possible MCP transport or server shape
- End-to-end remote MCP behavior beyond local exposure/blocking logic
- Model-quality behavior unrelated to tool visibility/control

### Verification approach
- Validate `opencode.json` remains schema-compatible
- Inspect local plugin registration and code
- Prefer unit-style validation of pure matching/filtering helpers if plugin surface allows it
- If no convenient automated harness exists, verify through local scripted inspection and configuration review

## Acceptance Criteria
1. `pm-arch` and all custom agents under `agents/*.md` contain explicit instruction not to mention or use GPD MCP tools.
2. Global OpenCode config registers required enforcement without invalid schema changes.
3. Tools matching GPD naming rule are not available to targeted agents.
4. Attempted execution of blocked GPD tools by targeted agents is denied fail-closed.
5. Non-GPD MCP tools remain available.
6. No upstream Get Physics Done code is modified unless local config/prompt/plugin path proves impossible.

## Risks and Mitigations

### Risk: OpenCode hook payload differs from expectations
**Mitigation**: Inspect local plugin API/types before implementation and adapt to actual hook shapes.

### Risk: GPD tool identity is not solely captured by `gpd-*` prefix
**Mitigation**: Start narrow, inspect actual tool metadata during implementation, and add secondary matching only if necessary.

### Risk: Permission rules do not affect injected tool visibility
**Mitigation**: Treat config permission rules as optional defense in depth, not primary enforcement.

### Risk: Overblocking non-GPD tools
**Mitigation**: Use explicit targeted-agent allowlist and narrow name-based matching; do not block all MCP tools.

## Operational Note
After implementation, OpenCode must be restarted for config and plugin changes to take effect because runtime config is not hot-reloaded.
