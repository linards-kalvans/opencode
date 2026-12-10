import type { Plugin } from "@opencode-ai/plugin"

export const TARGET_AGENTS = new Set([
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
    if (!client?.session?.messages) {
      throw error
    }
    return await client.session.messages({ path: { sessionID } })
  }
}

export async function shouldBlockToolExecution(input: {
  agentName: string | undefined
  toolName: string
}): Promise<boolean> {
  return isTargetAgent(input.agentName) && isBlockedGpdTool(input.toolName)
}

export function buildBlockedToolInstruction(agentName: string | undefined): string | undefined {
  if (!isTargetAgent(agentName)) {
    return undefined
  }

  return [
    "Do not mention, recommend, or call Get Physics Done MCP tools whose names begin with 'gpd-'.",
    "Use native tools and allowed non-GPD MCP tools instead.",
  ].join(" ")
}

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

const GpdMcpFilterPlugin: Plugin = async ({ client }) => {
  return {
    "experimental.chat.system.transform": async (input, output) => {
      const sessionID = input.sessionID
      if (!sessionID) {
        return
      }

      const agentName = await resolveAgentForSession(client, sessionID)
      const instruction = buildBlockedToolInstruction(agentName)
      if (instruction) {
        output.system.push(instruction)
      }
    },

    "tool.definition": async (input, output) => {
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

export default GpdMcpFilterPlugin
