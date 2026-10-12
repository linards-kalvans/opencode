# Kimaki runtime

Kimaki 0.31.0 runs from the pinned installation at
`~/.local/share/kimaki-runtime/0.31.0/node_modules/kimaki`. The systemd unit
in `runtime/kimaki.service` starts Kimaki, which owns its OpenCode child on
`127.0.0.1:34973` and loads `~/.kimaki/opencode-config.json` automatically.
The generated config includes Kimaki's OpenCode plugin, skills, and permission
timeout recovery. User and project configuration still apply.

The independent `opencode.service`, `opencode-daily-restart.timer`, and
`opencode-watchdog.timer` are disabled. Restarting OpenCode independently
interrupts model calls and can leave persisted parent task records unfinished.
Use `systemctl --user restart kimaki` for maintenance after checking that sessions
are idle. Restarting never resumes an interrupted task automatically.

`runtime/kimaki-healthcheck.timer` probes the JSON `/global/health` response
every five minutes. Two failed probes, separated by five seconds, restart
Kimaki and its OpenCode child, with a five-minute cooldown. A long model call
alone does not trigger a restart. This checks server health, not whether each
individual model response is progressing.

Local inference has a five-minute header timeout, a two-minute stream inactivity
timeout, and a twenty-minute total request timeout. These are per model request,
not a cap on the complete development session. Automatic compaction uses the
supported `compaction.auto` setting.

The runtime uses explicit executable paths and disables Kimaki's background
auto-upgrade. Install and validate a new pinned version before updating the
service; never modify compiled files inside an npx cache.

## Validation

```sh
pytest tests/test_agent_setup.py tests/test_kimaki_healthcheck.py -q
python -m json.tool opencode.json >/dev/null
systemctl --user status kimaki kimaki-healthcheck.timer
curl --fail http://127.0.0.1:34973/global/health
journalctl --user -u kimaki -n 80 --no-pager
```

Inspect `/config` with the `x-opencode-directory` header for each project to
confirm that Kimaki's plugin and project permissions are actually loaded. Do not
print provider secrets while checking configuration.

## Model alternatives

OpenCode Go pricing checked October 12, 2026; USD per million tokens:

| Model | Input | Output | Cached input |
| --- | ---: | ---: | ---: |
| Qwen3.8 Flash | 0.15 | 0.47 | 0.016 |
| DeepSeek V4.1 Flash, off-peak | 0.15 | 0.60 | 0.003 |
| DeepSeek V4.1 Flash, peak | 0.30 | 1.20 | 0.006 |
| MiMo V2.6 Flash | 0.14 | 0.28 | 0.0028 |
| GLM-5.3-Flash | 0.15 | 0.50 | 0.03 |

The software-engineer and recovery agents use `opencode-go/deepseek-v4.1-flash`
as the agreed replacement for Qwen3.8 Flash. This is an initial trial: existing DeepSeek V4 Flash tasks have completed successfully in this
setup, and V4.1 Flash has cheap cached input for long sessions. That is evidence
for trying the family, not a measured quality or reliability guarantee for V4.1.
MiMo V2.6 Flash is the cheaper alternative. Compare on the same bounded task
before drawing performance conclusions.

DeepSeek peak hours are weekdays 01:00–04:00 and 06:00–10:00 UTC. Qwen Flash
also charges $0.20 per million cache-write tokens. Go subscription allowances
differ by model, so token prices alone do not determine subscription value.

Source: <https://opencode.ai/docs/go/>.

## Permission acknowledgement hotfix

The pinned Kimaki 0.31.0 runtime has an explicit, reproducible patch in
`runtime/kimaki-permission-ack.patch`. It bypasses slow ownership lookups only
when an in-memory pending request matches the clicked thread, retains the user
authorization check, and consumes the request only after Discord acknowledges
the click. Failed acknowledgements leave the request available for another try.

`runtime/apply-kimaki-permission-patch.py` checks package version and exact file
hashes before applying; it refuses unexpected or partially modified files.
Source and compiled files are patched together. Run without `--apply` to dry-run.
The regression harness executes the actual patched compiled handlers with mocked
Discord/OpenCode calls.

The one-time `kimaki-permission-activation.timer` waits for all known projects
to have no busy sessions, pending permissions, or questions before restarting
Kimaki. It stops itself after successful activation. Inspect its journal with
`journalctl --user -u kimaki-permission-activation.service`. Directory-scoped
OpenCode API checks must use `?directory=...`; the old directory header does
not reliably scope status in OpenCode 1.19.0.
