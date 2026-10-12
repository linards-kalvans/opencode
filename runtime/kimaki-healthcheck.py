#!/usr/bin/env python3
"""Recover an unresponsive server; never restart merely for a long model call."""

import json
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen

URL = "http://127.0.0.1:34973/global/health"
STATE = Path.home() / ".cache/kimaki-healthcheck/last-restart"
COOLDOWN = 300


def healthy():
    try:
        with urlopen(URL, timeout=5) as response:
            return response.status == 200 and json.load(response).get("healthy") is True
    except (OSError, ValueError, AttributeError):
        return False


def main():
    active = subprocess.run(
        ["systemctl", "--user", "is-active", "--quiet", "kimaki.service"]
    )
    if active.returncode:
        print("Kimaki is inactive; leaving service recovery to systemd.")
        return
    if healthy():
        print("Kimaki-managed OpenCode is healthy.")
        return
    time.sleep(5)
    if healthy():
        print("OpenCode recovered on the second health probe.")
        return
    now = time.time()
    try:
        last = float(STATE.read_text())
    except (OSError, ValueError):
        last = 0
    if now - last < COOLDOWN:
        print("OpenCode is unhealthy; restart cooldown is active.")
        return
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(str(now))
    print("Two failed health probes; restarting Kimaki and its managed OpenCode.", flush=True)
    subprocess.run(["systemctl", "--user", "restart", "kimaki.service"], check=True)


if __name__ == "__main__":
    main()
