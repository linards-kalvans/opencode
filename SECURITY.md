# Security Notes for OpenCode Config

## Filesystem MCP Server
The filesystem MCP server grants read/write access to `/home/linards`. This is necessary for the multi-agent workflow but creates a large attack surface — any subagent can read/write anything in your home directory.

**Mitigations in place:**
- Subagents have `task: * deny` — they can only be invoked by pm-arch
- Task-relevant home-directory reads/writes are pre-authorized for primary agents and specialists; code-reviewer remains read-only. External paths outside home retain the default approval gate.
- Kimaki mediates all external access (you approve/deny commands in Discord)

**If you restrict access:** Change the MCP filesystem command to only your project directories:
```json
"filesystem": {
  "command": ["npx", "-y", "@modelcontextprotocol/server-filesystem", "/home/linards/projects"]
}
```

## Credentials
- **`opencode.env`** — gitignored. Contains server password and API keys.
- **`opencode.json.kimi`** / **`.openai`** — gitignored. Model overrides per interface.
- **`OPENCODE_LOCAL_API_KEY`** — referenced via `{env:}` syntax in config. Set in `opencode.env`.
- **`CONTEXT7_API_KEY`** — already uses `{env:}` syntax. Set in `opencode.env`.

## Kimaki Access Control
- Self-hosted Kimaki bot runs on this machine
- All Discord channels map to this project directory
- Users need "Kimaki" role to trigger sessions
- "no-kimaki" role blocks access
