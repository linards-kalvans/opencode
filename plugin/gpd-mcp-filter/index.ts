import { Plugin } from "@opencode/plugin"

/**
 * Block Get Physics Done MCP tools (`gpd-*`) for the agents that should not use them.
 *
 * V1 resolved the agent by fetching the session's message history (`client.session.messages`) and
 * cached it per session. V2 puts `agent` on the hook events, so that whole path is gone.
 */

const TARGET = new Set([
  "dev-quick",
  "dev-lead",
  "acceptance-engineer",
  "delivery-engineer",
  "functional-evaluator",
  "pm-arch",
  "research-quick",
  "research-lead",
  "software-engineer",
  "test-engineer",
  "code-reviewer",
  "docs-writer",
  "recovery",
])

const INSTRUCTION =
  "Do not mention, recommend, or call Get Physics Done MCP tools whose names begin with 'gpd-'. " +
  "Use native tools and allowed non-GPD MCP tools instead."

const GPD = /\bgpd-[a-z0-9_.:-]+/i

const isTarget = (agent: string | undefined) => typeof agent === "string" && TARGET.has(agent)
const isGpdTool = (tool: string) => tool.toLowerCase().startsWith("gpd-")

export default Plugin.define({
  id: "local.gpd-mcp-filter",
  async setup(ctx) {
    // Hard block: throwing here ends the tool call, same as the V1 `tool.execute.before` throw.
    await ctx.tool.hook("execute.before", (event) => {
      if (!isTarget(event.agent) || !isGpdTool(event.tool)) return
      throw new Error(
        `Tool '${event.tool}' is blocked for agent '${event.agent}'. ` +
          "Use native tools or allowed non-GPD MCP tools instead.",
      )
    })

    // Backstop for calls that never reach execute.before (permission gate first).
    await ctx.permission.hook("evaluate", (event) => {
      if (!isTarget(event.agent)) return
      const haystack = [event.action, ...event.resources, JSON.stringify(event.metadata ?? {})].join(" ")
      if (!GPD.test(haystack)) return
      event.effect = "deny"
      event.message = "gpd-* tools are disabled for this agent."
    })

    // Keep the same instruction the V1 `experimental.chat.system.transform` pushed.
    const push = (event: { agent: string; system: Array<{ type: "text"; text: string }> }) => {
      if (!isTarget(event.agent)) return
      event.system.push({ type: "text", text: INSTRUCTION })
    }
    await ctx.session.hook("context", push)
    await ctx.session.hook("compaction", push)
    await ctx.session.hook("generate", push)

    console.error(`[gpd-mcp-filter] armed for ${TARGET.size} agents`)
  },
})
