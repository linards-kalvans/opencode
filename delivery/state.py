"""Atomic, locked workflow state. Verification is a separate required gate."""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import tempfile


class StateError(ValueError):
    pass


TRANSITIONS = {
    "discovering": {"awaiting_contract_approval", "contract_ready"},
    "awaiting_contract_approval": {"contract_ready"},
    "contract_ready": {"baseline_ready"},
    "baseline_ready": {"implementing"},
    "implementing": {"evaluating"},
    "evaluating": {"repairing", "final_review"},
    "repairing": {"implementing", "evaluating"},
    "final_review": {"repairing"},
    "verified": set(),
    "delivered": set(),
}


def validate(state):
    if not isinstance(state, dict) or state.get("schema_version") != 1 or not isinstance(state.get("status"), str) or state.get("status") not in {*TRANSITIONS, "blocked", "paused"}:
        raise StateError("invalid state version or status")
    if not isinstance(state.get("next_action"), str) or not state["next_action"].strip():
        raise StateError("next action required")
    attempts = state.get("attempts")
    if not isinstance(attempts, dict) or any(not isinstance(attempts.get(k), dict) for k in ("repair_rounds", "transient_retries")):
        raise StateError("attempt counters required")
    for counts in attempts.values():
        if not isinstance(counts, dict) or any(type(v) is not int or v < 0 for v in counts.values()):
            raise StateError("invalid attempt counter")
    budgets = state.get("budgets")
    if not isinstance(budgets, dict) or type(budgets.get("schema_version")) is not int or budgets["schema_version"] != 1 or any(type(budgets.get(k)) is not int or budgets[k] < 1 for k in ("max_slices_per_run", "max_repair_rounds_per_slice", "max_transient_retries_per_operation")):
        raise StateError("invalid budgets")
    run = state.get("run")
    if not isinstance(run, dict) or not isinstance(run.get("id"), str) or not run["id"].strip() or type(run.get("slices_completed")) is not int or not 0 <= run["slices_completed"] <= budgets["max_slices_per_run"]:
        raise StateError("invalid run counter")
    if any(v > budgets["max_repair_rounds_per_slice"] for v in attempts["repair_rounds"].values()) or any(v > budgets["max_transient_retries_per_operation"] for v in attempts["transient_retries"].values()):
        raise StateError("attempt counter exceeds budget")
    if state["status"] in {"blocked", "paused"}:
        if state.get("previous_status") not in TRANSITIONS or state["previous_status"] in {"verified", "delivered"} or not state.get("blocker"):
            raise StateError("resumable state requires previous status and reason")
    return state


@contextmanager
def locked(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or path.with_suffix(path.suffix + ".lock").is_symlink():
        raise StateError("state and lock must not be symlinks")
    with open(path.with_suffix(path.suffix + ".lock"), "a+") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise StateError("delivery state is locked by another owner") from None
        try:
            yield
        finally:
            fcntl.flock(file, fcntl.LOCK_UN)


def write(path, state, *, allow_terminal=False):
    validate(state)
    if state["status"] in {"verified", "delivered"} and not allow_terminal:
        raise StateError("terminal state writes require gate authorization")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".state-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(state, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def read(path):
    if Path(path).is_symlink():
        raise StateError("state must not be a symlink")
    with open(path) as stream:
        return validate(json.load(stream))


def transition(state, target, next_action, reason=None):
    validate(state)
    old = state["status"]
    if old in {"blocked", "paused"}:
        raise StateError("resume requires reconciliation")
    elif target in {"blocked", "paused"} and old not in {"verified", "delivered"}:
        if not isinstance(reason, str) or not reason.strip():
            raise StateError("blocker reason required")
        state = {**state, "previous_status": old, "resume_next_action": state["next_action"], "blocker": reason}
    elif target not in TRANSITIONS[old]:
        raise StateError(f"illegal transition: {old} -> {target}")
    # Only the completion gate may implement final_review -> verified.
    result = {**state, "status": target, "next_action": next_action}
    return validate(result)
