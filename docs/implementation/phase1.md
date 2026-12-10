# Opt-in delivery foundation

This worktree adds `dev-lead` and three specialists. `pm-arch` remains the default. Select `dev-lead` explicitly in OpenCode. Models are configured once in `opencode.json` for the lead and in each specialist's Markdown frontmatter. `dev-lead` may delegate only to the six configured roles; specialists deny all task delegation. Existing research, Trello and model routing remain unchanged. No model switching is authorized implicitly.

This is a foundation, not a fully verified delivery system: the authoritative lock/amendment lifecycle, candidate/evidence verification, completion gate, budget enforcement, resume reconciliation and independent execution workflow are not implemented. Do not claim verified or delivered, and do not start a real project pilot until the gate and relevant acceptance criteria are implemented and checked.

## Commands and fallback

The four `command/*.md` files declare `agent: dev-lead` and `$ARGUMENTS` for `/deliver`, `/resume`, `/delivery-status` and `/evaluate`. Installed v2.4.4 returned an empty list for `api --standalone command.list`; binding and execution are **not verified**. The intended status prompt forbids writes, but a prompt is not a mechanical read-only boundary.

Until discovery works, select `dev-lead` explicitly and send a plain-language request. `python /path/to/opencode/delivery/fallback.py deliver 'request'` (or `resume ID`, `evaluate ID`) prints a request to paste. This only formats a prompt; it does not execute or verify an agent. For local, mechanically read-only status, run:

```sh
python /path/to/opencode/delivery/fallback.py status ID --root /path/to/project
```

Omit the ID only when exactly one delivery exists. The helper does not execute project commands or write files; it rejects invalid IDs and symlinked delivery records. Its current output reads the index and state only and does not validate evidence or Git status.

The five `skills/*/SKILL.md` files provide on-demand practices. `api --standalone skill.list` returned an empty list in the isolated smoke, so their native discovery is **not verified**. If unavailable, read the relevant files yourself and include their contents in the selected agent's request, subject to project and security rules. Native agent file access outside the project may be denied. Do not interpret skill text as authority to widen permissions. Cached Superpowers 7.0.2 source injects bootstrap instructions into top-level sessions with no demonstrated `dev-lead` opt-out; the unpinned working plugin remains unchanged until a safe, tested pin or migration is available.

## Adapter and artifacts

See [project adapter](../../delivery/ADAPTER.md) and [templates](../../delivery/templates/). Copy and adapt templates into `.delivery/<id>/` only as authorized by the target task. The acceptance template starts **pending**; an authorized contract must be recorded explicitly where required. `acceptance.schema.json` describes index shape; `delivery.contract.validate` additionally rejects duplicate IDs and pending approval, but neither proves selectors ran. Protect whole acceptance/fixture/runner directories so additions are visible. Store generated evidence outside Git, avoid secrets, and reset/stop only resources created for the delivery.

## Permission limits

The new roles deny Trello, filesystem MCP tools, GPD tools and external-directory access; native edit paths express default ownership. Project-specific acceptance paths and arbitrary application layouts may need an authorized, reviewed project configuration. A delivery engineer can use shell to bypass edit rules; arbitrary same-user code can alter files and evidence. Native allow/deny lists are defense in depth, not OS isolation. Use isolated synthetic environments and, where possible, read-only mounts or a separate OS identity. No production service, credentials, destructive unrelated action, publishing or force push is authorized by this workflow.

## Runtime smoke

Run `python tests/runtime_delivery_smoke.py /home/linards/.opencode/bin/opencode`. The script copies the worktree configuration and agent/skill/command/plugin files into temporary XDG locations, supplies `OPENCODE_CONFIG` and `OPENCODE_CONFIG_DIR`, strips API-key environment variables and disables model fetching and updates. It uses only standalone private server calls and removes its temporary files. OpenCode additionally discovers the existing `~/.opencode` source, so this is not a fully hermetic process. It checks the copied config source, default, model/role registration and resolved specialist task deny entries; it does not invoke models or prove actual permission enforcement, skill discovery or native command execution.

The completion gate validates all JUnit cases, totals and side effects; terminal API writes require explicit gate privilege. Status is recorded and unvalidated. Contract-declared protected inputs must all be frozen. Same-user file forgery and concurrent swaps remain outside the trust boundary; no sandbox is provided.
