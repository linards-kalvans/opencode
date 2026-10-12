#!/usr/bin/env python3
"""Apply the tested patch only to the exact pinned Kimaki files."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("directory", type=Path)
parser.add_argument("--apply", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parent
assert json.loads((args.directory / "package.json").read_text())["version"] == "0.31.0"
hashes = json.loads((root / "kimaki-permission-ack-hashes.json").read_text())
states = []
for item in hashes:
    digest = hashlib.sha256((args.directory / item["path"]).read_bytes()).hexdigest()
    assert digest in [item["before"], item["after"]], f"Unexpected contents: {item['path']}"
    states.append(digest == item["after"])
assert all(states) or not any(states), "Partially applied patch; inspect before continuing"
if all(states):
    print("Permission acknowledgement patch already applied.")
else:
    command = ["patch", "--batch", "-p1", "-i", str(root / "kimaki-permission-ack.patch")]
    if not args.apply:
        command.insert(1, "--dry-run")
    subprocess.run(command, cwd=args.directory, check=True)
    if args.apply:
        for item in hashes:
            digest = hashlib.sha256((args.directory / item["path"]).read_bytes()).hexdigest()
            assert digest == item["after"]
        print("Applied and verified permission acknowledgement patch.")
