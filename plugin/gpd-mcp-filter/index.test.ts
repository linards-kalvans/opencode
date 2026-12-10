import { describe, expect, mock, test } from "bun:test"

mock.module("@opencode/plugin", () => ({ Plugin: { define: (plugin: unknown) => plugin } }))
const plugin = (await import("./index")).default as any

describe("delivery agent GPD boundary", () => {
  test("new agents are blocked while other tools remain available", async () => {
    const hooks: Record<string, (event: any) => void> = {}
    const register = (group: string) => async (name: string, handler: (event: any) => void) => {
      hooks[`${group}.${name}`] = handler
    }
    await plugin.setup({ tool: { hook: register("tool") }, permission: { hook: register("permission") }, session: { hook: register("session") } })
    for (const agent of ["dev-lead", "acceptance-engineer", "delivery-engineer", "functional-evaluator"]) {
      expect(() => hooks["tool.execute.before"]({ agent, tool: "gpd-example" })).toThrow()
      expect(() => hooks["tool.execute.before"]({ agent, tool: "other" })).not.toThrow()
      const permission = { agent, action: "gpd-example", resources: [], effect: "allow" }
      hooks["permission.evaluate"](permission)
      expect(permission.effect).toBe("deny")
    }
  })
})
