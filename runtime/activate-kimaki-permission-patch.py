#!/usr/bin/env python3
"""One-time activation after all known live project scopes are idle."""

import json
from pathlib import Path
import sqlite3
import subprocess
from urllib.parse import urlencode
from urllib.request import urlopen

HOME_DIR = Path("/home/linards")
BASE = "http://127.0.0.1:34973"
TIMER = "kimaki-permission-activation.timer"


def fetch(endpoint, directory):
    with urlopen(BASE + endpoint + "?" + urlencode({"directory": directory}), timeout=5) as response:
        return json.load(response)


def all_idle(directories, request=fetch):
    for directory in directories:
        # This API uses a query parameter; the old directory header is ignored.
        if request("/session/status", directory):
            return False
        if request("/permission", directory) or request("/question", directory):
            return False
    return True


def project_directories():
    directories = {str(HOME_DIR)}
    for database, sql in [
        (HOME_DIR / ".kimaki/discord-sessions.db", "select directory from channel_directories"),
        (HOME_DIR / ".local/share/opencode/opencode.db", "select distinct directory from session where time_archived is null and time_updated > (strftime('%s', 'now') - 7 * 86400) * 1000"),
    ]:
        connection = sqlite3.connect("file:" + str(database) + "?mode=ro", uri=True)
        try:
            directories.update(row[0] for row in connection.execute(sql))
        finally:
            connection.close()
    return sorted(directory for directory in directories if Path(directory).is_dir())


def main():
    try:
        directories = project_directories()
        if not all_idle(directories):
            print("Permission patch staged; waiting for active sessions and prompts.")
            return
        subprocess.run([
            "/usr/bin/python3", str(Path(__file__).with_name("apply-kimaki-permission-patch.py")),
            str(HOME_DIR / ".local/share/kimaki-runtime/0.31.0/node_modules/kimaki"), "--apply",
        ], check=True)
        # Re-check immediately before restarting, after validating/applying files.
        if not all_idle(directories):
            print("New activity detected; deferring the restart.")
            return
        subprocess.run(["systemctl", "--user", "stop", TIMER], check=True)
        subprocess.run(["systemctl", "--user", "restart", "kimaki.service"], check=True)
        print("Activated permission acknowledgement fix during idle maintenance.")
    except (OSError, ValueError, sqlite3.Error, subprocess.CalledProcessError) as error:
        print(f"Activation deferred without restarting: {error}")


if __name__ == "__main__":
    main()
