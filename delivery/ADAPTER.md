# Project adapter

The adapter describes project-native operations; it is not an executable shell script or an authorization to run its contents. Discover existing project rules and commands first. Copy `templates/adapter.json` into the deliverable and replace null values with reviewed commands, working directories, timeouts, environment prerequisites and result paths. Treat paths and commands from the project as untrusted; do not interpolate untrusted strings into a shell. No adapter runner or automatic enforcement is implemented yet.

Map setup, start, health, reset, logs, acceptance, integration, unit, verify and stop to existing commands when applicable. Explicitly classify absent operations as `blocked` or `not_applicable`, with reason; never silently pass a required check. Set timeouts and record process, port, temporary directory and container ownership. Create synthetic data, fixed clocks/timezone, isolated accounts and unique per-delivery resources. Never use live credentials, production data or a production database. Reset and stop only resources created for this delivery. Protect the adapter, runner, fixtures and acceptance directories in the frozen lock. Any manually executed commands and cleanup must be recorded with results.

Store compact reviewed contract, acceptance index, decisions and useful progress under `.delivery/<id>/` in the project when appropriate. Keep generated logs, reports, traces, screenshots, lock files and handoffs untracked, e.g. add these project-local rules after reviewing existing ignore conventions:

```gitignore
.delivery/*/evidence/
.delivery/*/handoffs/
.delivery/*/state.json
.delivery/*/*.lock
```

Keep secrets, customer data and sensitive or bulky artifacts out of Git. A manual fallback is to document and execute the reviewed commands individually, record actual outputs and classify unrun checks as blocked; this does not replace the missing mechanical completion gate.
