import { describe, expect, test } from "bun:test"
import {
  TARGET_AGENTS,
  buildBlockedToolInstruction,
  fetchSessionMessagesCompat,
  isBlockedGpdTool,
  isTargetAgent,
  resolveAgentFromMessages,
  shouldBlockToolExecution,
} from "./gpd-mcp-filter"

describe("gpd mcp filter helpers", () => {
  test("target agent list includes expected custom agents only", () => {
    expect(TARGET_AGENTS).toEqual(
      new Set([
        "dev-quick",
        "pm-arch",
        "research-quick",
        "research-lead",
        "software-engineer",
        "test-engineer",
        "code-reviewer",
        "docs-writer",
        "recovery",
      ])
    )
  })

  test("isTargetAgent accepts only targeted agents", () => {
    expect(isTargetAgent("dev-quick")).toBe(true)
    expect(isTargetAgent("pm-arch")).toBe(true)
    expect(isTargetAgent("docs-writer")).toBe(true)
    expect(isTargetAgent("research-quick")).toBe(true)
    expect(isTargetAgent("research-lead")).toBe(true)
    expect(isTargetAgent("general")).toBe(false)
    expect(isTargetAgent(undefined)).toBe(false)
  })

  test("isBlockedGpdTool matches only gpd-prefixed tools", () => {
    expect(isBlockedGpdTool("gpd-conventions")).toBe(true)
    expect(isBlockedGpdTool("gpd-errors")).toBe(true)
    expect(isBlockedGpdTool("")).toBe(false)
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

  test("resolveAgentFromMessages returns undefined for missing usable agents", () => {
    expect(resolveAgentFromMessages([])).toBeUndefined()
    expect(resolveAgentFromMessages([{ info: { agent: "" } }])).toBeUndefined()
  })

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

  test("blocked execution is denied only for targeted agent and gpd tool", async () => {
    await expect(
      shouldBlockToolExecution({ agentName: "pm-arch", toolName: "gpd-conventions" })
    ).resolves.toBe(true)

    await expect(
      shouldBlockToolExecution({ agentName: "pm-arch", toolName: "context7_query-docs" })
    ).resolves.toBe(false)

    for (const agentName of ["dev-quick", "research-quick", "research-lead"]) {
      await expect(
        shouldBlockToolExecution({ agentName, toolName: "gpd-conventions" })
      ).resolves.toBe(true)
      await expect(
        shouldBlockToolExecution({ agentName, toolName: "filesystem_read_text_file" })
      ).resolves.toBe(false)
    }

    await expect(
      shouldBlockToolExecution({ agentName: "general", toolName: "gpd-conventions" })
    ).resolves.toBe(false)
  })

  test("buildBlockedToolInstruction only returns text for targeted agents", () => {
    expect(buildBlockedToolInstruction("pm-arch")).toContain("Do not mention, recommend, or call")
    expect(buildBlockedToolInstruction("general")).toBeUndefined()
    expect(buildBlockedToolInstruction(undefined)).toBeUndefined()
  })
})
