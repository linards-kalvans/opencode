# GPD MCP Filter Implementation Plan

> **Status: COMPLETE (2026-06-09).** Plugin implemented and registered in `opencode.json`; three-layer block (per-agent `gpd-*: deny`, `experimental.chat.system.transform` prompt injection, fail-closed `tool.execute.before`) in place across all six target agents. Verified: `cd plugin && bun test gpd-mcp-filter.test.ts` → 8 pass / 0 fail. Checkboxes below marked done to reflect the achieved end state.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Hide and block Get Physics Done `gpd-*` MCP tools for `pm-arch` and custom agents while preserving non-GPD MCP tools such as `filesystem` and `context7`.

**Architecture:** Add explicit per-agent permission denies for `gpd-*` so OpenCode can hide or suppress those tools for targeted agents at config level, then add a local plugin that identifies targeted agents from session metadata and denies execution of any blocked GPD tool as a fail-closed fallback. Reinforce both layers with explicit prompt instructions in custom agent files.

**Tech Stack:** OpenCode global config (`opencode.json`), Markdown prompt files, TypeScript plugin loaded directly by OpenCode, Bun test runner for plugin helper tests, Python JSON validation for config syntax.

---

## 1. Design decisions

### 1.1 Runtime enforcement lives in a local plugin
- **Why:** `gpd-*` MCP tools come from Get Physics Done runtime/plugin injection, not from static `mcp` config entries. Static config alone is unlikely to control visibility reliably.
- **Decision:** Create `plugin/gpd-mcp-filter.ts` and register it in `opencode.json`.

### 1.2 Block only narrow GPD tool patterns
- **Why:** Requirement explicitly says keep non-GPD MCPs usable.
- **Decision:** Start with tool names beginning with `gpd-`. Only expand matching if inspection during implementation proves actual tool metadata uses a different stable identifier.

### 1.3 Target only selected agents
- **Why:** User requested `pm-arch` plus custom agents in `agents/*.md`, not blanket runtime-wide blocking.
- **Decision:** Hardcode current target set in plugin helper:
  - `pm-arch`
  - `software-engineer`
  - `test-engineer`
  - `code-reviewer`
  - `docs-writer`
  - `recovery`

### 1.4 Infer active agent from session messages
- **Why:** `tool.definition` hook has only `toolID`, and `tool.execute.before` has only `tool`, `sessionID`, and `callID`. Plugin API does not pass current agent directly in these hooks.
- **Decision:** Fetch session messages through OpenCode client and resolve current agent from latest message metadata, following existing pattern already used in `plugin/tokenscope-lib/skill.ts`.

### 1.5 Use agent permission denies as first-line visibility control
- **Why:** `tool.definition` hook cannot remove tools entirely because it only mutates description and parameters, and current local plugin API does not pass session or agent context into that hook. Agent permission rules are therefore best chance to suppress `gpd-*` tools before they reach targeted agents.
- **Decision:** Add explicit `"gpd-*": "deny"` permission entries to targeted agents, then validate behavior with runtime checks and config review.

### 1.6 Fail closed on execution and reinforce system prompt
- **Why:** Even with permission denies, dynamic injection may still leak execution surface in edge cases.
- **Decision:**
  - In `tool.execute.before`, throw or otherwise abort blocked tool execution for targeted agents.
  - In `experimental.chat.system.transform`, append a short system rule reinforcing that `gpd-*` tools are unavailable to the targeted agent.
  - Do not rely on `tool.definition` for core behavior unless implementation discovers a safe per-session context source.

## 2. File-by-file plan

### Files to create
- `plugin/gpd-mcp-filter.ts`
  - Local OpenCode plugin entry.
  - Exports pure helpers for:
    - `TARGET_AGENTS`
    - `isTargetAgent(agentName: string | undefined): boolean`
    - `isBlockedGpdTool(toolName: string): boolean`
    - `resolveAgentFromMessages(messages: Array<{ info?: { agent?: string } }>): string | undefined`
    - `fetchSessionMessagesCompat(client: any, sessionID: string): Promise<any>`
  - Plugin hooks:
    - `experimental.chat.system.transform`
    - `tool.definition`
    - `tool.execute.before`

- `plugin/gpd-mcp-filter.test.ts`
  - Bun unit tests for helper logic and session-agent resolution.
  - Does not attempt full OpenCode plugin harness.

### Files to modify
- `opencode.json`
  - Register local plugin path in `plugin` array.
  - Add targeted permission deny entry for `gpd-*` under `agent.pm-arch.permission`.
  - Preserve all unrelated config.

- `prompts/pm-arch.md`
  - Add explicit instruction not to mention, recommend, or call GPD MCP tools; use native tools and allowed non-GPD MCP tools instead.

- `agents/software-engineer.md`
- `agents/test-engineer.md`
- `agents/code-reviewer.md`
- `agents/docs-writer.md`
- `agents/recovery.md`
  - Add parallel concise instruction forbidding mention/use of GPD MCP tools.
  - Add per-agent permission deny entry `gpd-*: deny` in frontmatter.

### Files not to modify
- `plugin/tokenscope.ts`
- `plugin/tokenscope-lib/**`
- Upstream Get Physics Done plugin/package code
- `mcp.filesystem`
- `mcp.context7`

## 3. Test strategy

### Framework
- Use Bun test for TypeScript helper tests: `bun test plugin/gpd-mcp-filter.test.ts`
- Use Python JSON parser for config syntax validation: `python -m json.tool opencode.json > /dev/null`

### What to test
- `isTargetAgent` returns true only for six targeted agents.
- `isBlockedGpdTool` matches `gpd-*` names and rejects non-GPD names.
- `resolveAgentFromMessages` uses latest non-empty `info.agent` value.
- `fetchSessionMessagesCompat` uses primary path first and fallback path second.
- System-transform helper emits block instruction only for targeted agents.
- Execution gate refuses blocked tools for targeted agents and permits others.
- Config and agent permission entries explicitly deny `gpd-*` for targeted agents.

### What not to test
- Full OpenCode session lifecycle.
- Get Physics Done internals.
- Networked MCP requests.
- Non-targeted runtime behavior beyond helper-level logic.

## 4. Acceptance criteria per unit

### Unit A — Prompt and agent instruction cleanup
- Every targeted prompt file contains explicit no-GPD-tool instruction.
- Instruction is narrow: block GPD tools only, not all MCPs.

### Unit B — Plugin registration and helper logic
- `opencode.json` loads local plugin path without schema breakage.
- Helper tests cover agent targeting and tool matching.

### Unit C — Runtime block behavior
- Targeted agent sessions receive system-level instruction that GPD tools are unavailable.
- Targeted agent configs deny `gpd-*` tools.
- Blocked tool execution is denied fail-closed.
- Non-GPD tools remain allowed.

### Unit D — Verification and operational readiness
- Tests pass.
- `opencode.json` validates as JSON.
- Final note reminds user to restart OpenCode.

## 5. Documentation scope
- No README or ADR work required unless implementation uncovers a standing local plugin policy that needs durable documentation.
- Minimum documentation change is plan/spec only.
- If implementation adds user-facing operational note, keep it in final handoff, not README, unless requested.

---

### Task 1: Add failing helper tests for target/tool matching and agent resolution

**Files:**
- Create: `plugin/gpd-mcp-filter.test.ts`
- Test: `plugin/gpd-mcp-filter.test.ts`

- [x] **Step 1: Write failing tests for target agent and blocked tool helpers**

```ts
import { describe, expect, test } from "bun:test"
import {
  TARGET_AGENTS,
  isBlockedGpdTool,
  isTargetAgent,
  resolveAgentFromMessages,
} from "./gpd-mcp-filter"

describe("gpd mcp filter helpers", () => {
  test("target agent list includes expected custom agents only", () => {
    expect(TARGET_AGENTS).toEqual(
      new Set([
        "pm-arch",
        "software-engineer",
        "test-engineer",
        "code-reviewer",
        "docs-writer",
        "recovery",
      ])
    )
  })

  test("isTargetAgent accepts only targeted agents", () => {
    expect(isTargetAgent("pm-arch")).toBe(true)
    expect(isTargetAgent("docs-writer")).toBe(true)
    expect(isTargetAgent("general")).toBe(false)
    expect(isTargetAgent(undefined)).toBe(false)
  })

  test("isBlockedGpdTool matches only gpd-prefixed tools", () => {
    expect(isBlockedGpdTool("gpd-conventions")).toBe(true)
    expect(isBlockedGpdTool("gpd-errors")).toBe(true)
    expect(isBlockedGpdTool("context7_query-docs")).toBe(false)
    expect(isBlockedGpdTool("filesystem_read_text_file")).toBe(false)
  })

  test("resolveAgentFromMessages returns latest non-empty agent name", () => {
    const messages = [
      { info: { agent: "software-engineer" } },
      { info: { agent: "" } },
      { info: { agent: "docs-writer" } },
    ]

    expect(resolveAgentFromMessages(messages)).toBe("docs-writer")
  })
})
```

- [x] **Step 2: Run test to verify it fails**

Run: `bun test plugin/gpd-mcp-filter.test.ts`
Expected: FAIL with module-not-found or missing-export errors for `./gpd-mcp-filter`.

- [x] **Step 3: Commit red-phase test file only if repo convention allows red commits; otherwise keep unstaged until green**

No commit required yet if you prefer red-green in one local changeset.

### Task 2: Add failing tests for session fetch compatibility and execution gate behavior

**Files:**
- Modify: `plugin/gpd-mcp-filter.test.ts`
- Test: `plugin/gpd-mcp-filter.test.ts`

- [x] **Step 1: Extend tests for session fetch fallback and execution gating**

```ts
test("fetchSessionMessagesCompat uses fallback sessionID path when id path fails", async () => {
  const calls: any[] = []
  const client = {
    session: {
      messages: async (input: any) => {
        calls.push(input)
        if (input?.path?.id) {
          throw new Error("primary path unsupported")
        }
        return { data: [{ info: { agent: "pm-arch" } }] }
      },
    },
  }

  const result = await fetchSessionMessagesCompat(client, "abc123")
  expect(result).toEqual({ data: [{ info: { agent: "pm-arch" } }] })
  expect(calls).toEqual([{ path: { id: "abc123" } }, { path: { sessionID: "abc123" } }])
})

test("blocked execution is denied for targeted agent and gpd tool", async () => {
  await expect(
    shouldBlockToolExecution({ agentName: "pm-arch", toolName: "gpd-conventions" })
  ).resolves.toBe(true)

  await expect(
    shouldBlockToolExecution({ agentName: "pm-arch", toolName: "context7_query-docs" })
  ).resolves.toBe(false)

  await expect(
    shouldBlockToolExecution({ agentName: "general", toolName: "gpd-conventions" })
  ).resolves.toBe(false)
})
```

- [x] **Step 2: Run test to verify it fails**

Run: `bun test plugin/gpd-mcp-filter.test.ts`
Expected: FAIL with missing helper export errors for `fetchSessionMessagesCompat` and `shouldBlockToolExecution`.

### Task 3: Implement minimal helper layer in local plugin file

**Files:**
- Create: `plugin/gpd-mcp-filter.ts`
- Test: `plugin/gpd-mcp-filter.test.ts`

- [x] **Step 1: Create helper exports with no hook logic yet**

```ts
import type { Plugin } from "@opencode-ai/plugin"

export const TARGET_AGENTS = new Set([
  "pm-arch",
  "software-engineer",
  "test-engineer",
  "code-reviewer",
  "docs-writer",
  "recovery",
])

export function isTargetAgent(agentName: string | undefined): boolean {
  return typeof agentName === "string" && TARGET_AGENTS.has(agentName)
}

export function isBlockedGpdTool(toolName: string): boolean {
  return toolName.startsWith("gpd-")
}

export function resolveAgentFromMessages(messages: Array<{ info?: { agent?: string } }>): string | undefined {
  return [...messages]
    .reverse()
    .map((message) => message.info?.agent)
    .find((value): value is string => typeof value === "string" && value.trim().length > 0)
}

export async function fetchSessionMessagesCompat(client: any, sessionID: string): Promise<any> {
  try {
    return await client.session.messages({ path: { id: sessionID } })
  } catch (error) {
    if (!client?.session?.messages) throw error
    return await client.session.messages({ path: { sessionID } })
  }
}

export async function shouldBlockToolExecution(input: {
  agentName: string | undefined
  toolName: string
}): Promise<boolean> {
  return isTargetAgent(input.agentName) && isBlockedGpdTool(input.toolName)
}

const GpdMcpFilterPlugin: Plugin = async () => ({})
export default GpdMcpFilterPlugin
```

- [x] **Step 2: Run tests to verify helper layer passes**

Run: `bun test plugin/gpd-mcp-filter.test.ts`
Expected: PASS for helper tests; no runtime hook behavior covered yet.

- [x] **Step 3: Commit helper foundation**

```bash
git add plugin/gpd-mcp-filter.ts plugin/gpd-mcp-filter.test.ts
git commit -m "feat: add gpd tool filter helpers"
```

### Task 4: Add failing tests for system instruction helper only

**Files:**
- Modify: `plugin/gpd-mcp-filter.test.ts`
- Test: `plugin/gpd-mcp-filter.test.ts`

- [x] **Step 1: Add tests for system-level reinforcement helper**

```ts
import { buildBlockedToolInstruction } from "./gpd-mcp-filter"

test("buildBlockedToolInstruction only returns text for targeted agents", () => {
  expect(buildBlockedToolInstruction("pm-arch")).toContain("Do not mention, recommend, or call")
  expect(buildBlockedToolInstruction("general")).toBeUndefined()
})
```

- [x] **Step 2: Run test to verify it fails**

Run: `bun test plugin/gpd-mcp-filter.test.ts`
Expected: FAIL with missing-export error for `buildBlockedToolInstruction`.

### Task 5: Implement system-instruction helper

**Files:**
- Modify: `plugin/gpd-mcp-filter.ts`
- Test: `plugin/gpd-mcp-filter.test.ts`

- [x] **Step 1: Add helper function for system instruction**

```ts
export function buildBlockedToolInstruction(agentName: string | undefined): string | undefined {
  if (!isTargetAgent(agentName)) {
    return undefined
  }

  return (
    "Do not mention, recommend, or call Get Physics Done MCP tools whose names begin with 'gpd-'. " +
    "Use native tools and allowed non-GPD MCP tools instead."
  )
}
```

- [x] **Step 2: Run tests to verify they pass**

Run: `bun test plugin/gpd-mcp-filter.test.ts`
Expected: PASS.

- [x] **Step 3: Commit helper expansion**

```bash
git add plugin/gpd-mcp-filter.ts plugin/gpd-mcp-filter.test.ts
git commit -m "feat: add gpd tool mutation helpers"
```

### Task 6: Implement plugin hooks using session-based agent detection

**Files:**
- Modify: `plugin/gpd-mcp-filter.ts`
- Test: `plugin/gpd-mcp-filter.test.ts`

- [x] **Step 1: Add cached session-agent resolver helper**

```ts
const sessionAgentCache = new Map<string, string | undefined>()

export async function resolveAgentForSession(client: any, sessionID: string): Promise<string | undefined> {
  if (sessionAgentCache.has(sessionID)) {
    return sessionAgentCache.get(sessionID)
  }

  const response = await fetchSessionMessagesCompat(client, sessionID)
  const messages = (response?.data ?? response) as Array<{ info?: { agent?: string } }>
  const agentName = Array.isArray(messages) ? resolveAgentFromMessages(messages) : undefined
  sessionAgentCache.set(sessionID, agentName)
  return agentName
}
```

- [x] **Step 2: Implement runtime hooks**

```ts
const GpdMcpFilterPlugin: Plugin = async ({ client }) => {
  return {
    "experimental.chat.system.transform": async (input, output) => {
      const sessionID = input.sessionID
      if (!sessionID) return

      const agentName = await resolveAgentForSession(client, sessionID)
      const instruction = buildBlockedToolInstruction(agentName)
      if (instruction) {
        output.system.push(instruction)
      }
    },

    "tool.definition": async (input, output) => {
      // Hook lacks session or agent context in current local plugin API.
      // Visibility control should come from per-agent permission denies in config/frontmatter.
      // Keep definition hook inert unless a safe context source is discovered during implementation.
      void input
      void output
    },

    "tool.execute.before": async (input) => {
      const agentName = await resolveAgentForSession(client, input.sessionID)
      const blocked = await shouldBlockToolExecution({ agentName, toolName: input.tool })
      if (blocked) {
        throw new Error(
          `Tool '${input.tool}' is blocked for agent '${agentName}'. Use native tools or allowed non-GPD MCP tools instead.`
        )
      }
    },
  }
}
```

- [x] **Step 3: Re-run tests**

Run: `bun test plugin/gpd-mcp-filter.test.ts`
Expected: PASS.

- [x] **Step 4: Optional manual check of exported module shape**

Run: `bun run --eval "import plugin from './plugin/gpd-mcp-filter.ts'; console.log(typeof plugin)"`
Expected: `function`

- [x] **Step 5: Commit runtime hook implementation**

```bash
git add plugin/gpd-mcp-filter.ts plugin/gpd-mcp-filter.test.ts
git commit -m "feat: block gpd tools for custom agents"
```

### Task 7: Register plugin in global OpenCode config and pm-arch permissions

**Files:**
- Modify: `opencode.json`
- Test: `opencode.json`

- [x] **Step 1: Add local plugin path to plugin array without removing existing plugin**

Change:

```json
"plugin": ["superpowers@git+https://github.com/obra/superpowers.git"]
```

To:

```json
"plugin": [
  "superpowers@git+https://github.com/obra/superpowers.git",
  "./plugin/gpd-mcp-filter.ts"
]
```

- [x] **Step 2: Add `gpd-*` deny rule to `agent.pm-arch.permission` as first-line visibility control**

Add entry alongside existing permission rules:

```json
"gpd-*": "deny"
```

Do **not** invent unsupported top-level permission keys. Add only under existing permission object.

- [x] **Step 3: Validate JSON syntax**

Run: `python -m json.tool opencode.json > /dev/null`
Expected: command exits 0 with no output.

- [x] **Step 4: Commit config registration**

```bash
git add opencode.json
git commit -m "chore: register gpd filter plugin"
```

### Task 8: Add no-GPD-tool instruction to pm-arch prompt

**Files:**
- Modify: `prompts/pm-arch.md`
- Test: `prompts/pm-arch.md`

- [x] **Step 1: Add explicit instruction near output-style / operating rules**

Insert concise rule such as:

```md
## GPD MCP tool boundary
- Do not mention, recommend, or call Get Physics Done MCP tools whose names begin with `gpd-`.
- Use native tools and allowed non-GPD MCP tools only.
```

- [x] **Step 2: Verify prompt still matches current role and does not block `filesystem` or `context7`**

Read changed section and confirm rule names only `gpd-*` tools.

- [x] **Step 3: Commit prompt change**

```bash
git add prompts/pm-arch.md
git commit -m "docs: block gpd tools in pm-arch prompt"
```

### Task 9: Add no-GPD-tool instruction and `gpd-*` deny permission to custom agent files

**Files:**
- Modify: `agents/software-engineer.md`
- Modify: `agents/test-engineer.md`
- Modify: `agents/code-reviewer.md`
- Modify: `agents/docs-writer.md`
- Modify: `agents/recovery.md`

- [x] **Step 1: Insert narrow instruction block into each agent file**

Use same core text, adapted minimally to each file:

```md
## GPD MCP tool boundary
Do not mention, recommend, or call Get Physics Done MCP tools whose names begin with `gpd-`.
Use native tools and allowed non-GPD MCP tools instead.
```

- [x] **Step 2: Add `gpd-*` deny entry to each agent frontmatter permission block**

Example shape inside each `permission:` object:

```yaml
permission:
  gpd-*: deny
```

If a file already has nested permission rules, add `gpd-*: deny` as sibling entry under `permission:` without disturbing existing keys.

- [x] **Step 3: Verify all five files now contain instruction and permission deny exactly once**

Run: `rg -n "GPD MCP tool boundary|gpd-\*: deny|gpd-" agents prompts/pm-arch.md`
Expected: one intentional instruction block per targeted file and one `gpd-*: deny` entry per targeted agent file.

- [x] **Step 4: Commit agent prompt changes**

```bash
git add agents/software-engineer.md agents/test-engineer.md agents/code-reviewer.md agents/docs-writer.md agents/recovery.md
git commit -m "docs: block gpd tools in custom agents"
```

### Task 10: Run full verification and capture restart requirement

**Files:**
- Verify only; no required file creation

- [x] **Step 1: Run targeted plugin tests**

Run: `bun test plugin/gpd-mcp-filter.test.ts`
Expected: PASS.

- [x] **Step 2: Validate config syntax again**

Run: `python -m json.tool opencode.json > /dev/null`
Expected: exit 0.

- [x] **Step 3: Inspect diff for scope control**

Run: `git diff -- plugin/gpd-mcp-filter.ts plugin/gpd-mcp-filter.test.ts opencode.json prompts/pm-arch.md agents/software-engineer.md agents/test-engineer.md agents/code-reviewer.md agents/docs-writer.md agents/recovery.md`
Expected: only targeted plugin/config/prompt changes.

- [x] **Step 4: Prepare final handoff note**

Final handoff must state:
- `gpd-*` tools denied in targeted agent permissions and blocked again at runtime by plugin fallback
- `filesystem` and `context7` left intact
- OpenCode restart required because config/plugins are loaded only at startup

- [x] **Step 5: Commit verification-safe final state if not already committed**

```bash
git status
```

Expected: clean working tree or only intentional uncommitted changes that user requested to keep.

---

## Self-review checklist

### Spec coverage
- Requirement to clean prompts: covered by Tasks 8 and 9.
- Requirement to block runtime use: covered by Tasks 3, 5, and 6.
- Keep non-GPD MCP tools: covered by narrow matcher and verification in Tasks 1, 5, 6, and 10.
- Prefer config/prompt first, plugin if needed: reflected in design decisions and Task 7, with plugin as primary runtime enforcement because API inspection showed dynamic injection and limited hook context.
- Avoid upstream GPD edits: enforced in file boundaries.

### Placeholder scan
- No `TODO`/`TBD` placeholders in tasks.
- Every run step has explicit command.
- Every code-writing step includes concrete code snippets.

### Type consistency
- Helper names are consistent across tests and implementation:
  - `isTargetAgent`
  - `isBlockedGpdTool`
  - `resolveAgentFromMessages`
  - `fetchSessionMessagesCompat`
  - `shouldBlockToolExecution`
  - `buildBlockedToolInstruction`
  - `resolveAgentForSession`

### Implementation caution discovered during planning
- `tool.definition` hook does **not** receive session or agent context in current local plugin API. Plan therefore keeps primary visibility control in per-agent permission denies, with `experimental.chat.system.transform` plus `tool.execute.before` as reinforcement and fallback. If implementation discovers a safe way to obtain per-session context for definitions, it may upgrade definition handling, but must not broaden scope.
