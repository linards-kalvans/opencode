#!/usr/bin/env python3
"""Recover an unresponsive OpenCode service; never restart merely for a long model call — V2.

V1 polled `http://127.0.0.1:34973/global/health` and restarted `kimaki.service`, which *owned* the
OpenCode process. On V2 they are separate: the service is its own process, so restarting Kimaki
cannot fix it (and used to hide the failure). This probes `GET /api/info` with the service
credentials and restarts the service, then the bot once, so its socket is re-established.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

for candidate in (Path.home() / ".hermes/scripts", Path("/home/linards/.hermes/scripts")):
    if candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break
import opencode_v2 as oc  # noqa: E402

STATE = Path.home() / ".cache/kimaki-healthcheck/last-restart"
COOLDOWN = 300


def healthy() -> bool:
    try:
        payload = oc.api("/api/info", timeout=5)
    except Exception:  # noqa: BLE001 - unreachable/unauthenticated is exactly what we test for
        return False
    if isinstance(payload, dict) and "data" in payload:
        payload = payload["data"]
    return isinstance(payload, dict) and bool(payload)


def restart_service() -> None:
    subprocess.run(["opencode", "service", "restart"], check=False, timeout=120)


def main() -> None:
    if healthy():
        print("OpenCode service is healthy.")
        return
    time.sleep(5)
    if healthy():
        print("OpenCode service recovered on the second health probe.")
        return

    now = time.time()
    try:
        last = float(STATE.read_text())
    except (OSError, ValueError):
        last = 0
    if now - last < COOLDOWN:
        print("OpenCode service is unhealthy; restart cooldown is active.")
        return

    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(str(now))
    print("Two failed health probes; restarting the OpenCode service.", flush=True)
    restart_service()

    # The bot's connection to the service dies with it; restart it once, and only if it was running.
    active = subprocess.run(["systemctl", "--user", "is-active", "--quiet", "kimaki.service"])
    if active.returncode == 0:
        subprocess.run(["systemctl", "--user", "restart", "kimaki.service"], check=False, timeout=120)
        print("Restarted kimaki.service to reconnect.")


if __name__ == "__main__":
    main()
