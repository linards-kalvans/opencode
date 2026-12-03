import type { Plugin } from "@opencode-ai/plugin"
import { closeSync, openSync, readSync, statSync } from "node:fs"

/**
 * Provider-limit failover for opencode 1.19.x.
 *
 * OpenCode itself has no fallback chain: on `usage limit has been reached` it re-issues the same
 * model a handful of times and then aborts the turn (verified in the server log). The supported
 * seam on 1.19.x is `chat.message`: the assistant call is resolved from the *user message's*
 * model (SessionPrompt.createUserMessage -> model), so rewriting it here routes the turn.
 *
 * Trigger: the opencode log is tailed for a usage-limit line naming this exact provider/model
 * within `cooldown_seconds`. That keeps the trigger honest (it is the provider's own error, not a
 * guess) and needs no external state file or cron.
 *
 * Options (plugin tuple in opencode.json):
 *   { "mappings": { "openai/gpt-6.2-sol": "opencode-go/deepseek-v4.1-flash" },
 *     "log": "/home/linards/.local/share/opencode/log/opencode.log",
 *     "cooldown_seconds": 3600 }
 */
const P: Plugin = async (_input, rawOptions) => {
  const options = (rawOptions ?? {}) as {
    mappings?: Record<string, string>
    log?: string
    cooldown_seconds?: number
  }
  const mappings = options.mappings ?? {}
  const logPath = options.log ?? ""
  const cooldownMs = (options.cooldown_seconds ?? 3600) * 1000

  const TAIL_BYTES = 400_000

  function readTail(): string {
    if (!logPath) return ""
    try {
      const size = statSync(logPath).size
      const start = Math.max(0, size - TAIL_BYTES)
      const fd = openSync(logPath, "r")
      try {
        const buf = Buffer.alloc(size - start)
        readSync(fd, buf, 0, buf.length, start)
        return buf.toString("utf8")
      } finally {
        closeSync(fd)
      }
    } catch {
      return ""
    }
  }

  function limitedRecently(providerID: string, modelID: string): boolean {
    const tail = readTail()
    if (!tail) return false
    const needle = `providerID=${providerID} modelID=${modelID}`
    const now = Date.now()
    let newest = 0
    for (const line of tail.split("\n")) {
      if (!line.includes("usage limit has been reached")) continue
      if (!line.includes(needle)) continue
      const match = line.match(/^timestamp=(\S+)/)
      if (!match) continue
      const at = Date.parse(match[1])
      if (Number.isFinite(at) && at > newest) newest = at
    }
    return newest > 0 && now - newest < cooldownMs
  }

  console.error(
    `[kimaki-fallback] armed: ${Object.keys(mappings).length} mapping(s), cooldown ${options.cooldown_seconds ?? 3600}s, log ${logPath}`,
  )

  return {
    "chat.message": async (_event, output) => {
      const model = output.message?.model
      if (!model) return
      const key = `${model.providerID}/${model.modelID}`
      const target = mappings[key]
      if (!target) return
      if (!limitedRecently(model.providerID, model.modelID)) return
      const slash = target.indexOf("/")
      if (slash <= 0) return
      output.message.model = {
        providerID: target.slice(0, slash),
        modelID: target.slice(slash + 1),
      } as typeof model
      console.error(`[kimaki-fallback] ${key} is rate-limited -> routing this turn to ${target}`)
    },
  }
}

export default P
