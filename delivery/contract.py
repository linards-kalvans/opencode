"""Validate and freeze acceptance inputs; no third-party dependencies."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


class ContractError(ValueError):
    """The acceptance contract or its protected inputs are invalid."""


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def digest(value):
    return "sha256:" + hashlib.sha256(value).hexdigest()


def validate(index):
    if not isinstance(index, dict) or type(index.get("schema_version")) is not int or index.get("schema_version") != 1:
        raise ContractError("unsupported acceptance schema")
    if not isinstance(index.get("deliverable_id"), str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", index["deliverable_id"]):
        raise ContractError("invalid deliverable ID")
    if type(index.get("contract_revision")) is not int or index["contract_revision"] < 1:
        raise ContractError("invalid contract revision")
    if not isinstance(index.get("approval_policy"), str) or index.get("approval_policy") not in {"material", "explicit-contract"}:
        raise ContractError("invalid approval policy")
    if index.get("approval_status") != "authorized" or index.get("material_ambiguity") is not False:
        raise ContractError("approval or material decision outstanding")
    paths = index.get("protected_inputs")
    if not isinstance(paths, list) or not paths or any(not isinstance(p, str) or not p or Path(p).is_absolute() or any(part in ("..", ".") for part in p.split("/")) or "//" in p or p.endswith("/") for p in paths) or len(paths) != len(set(paths)):
        raise ContractError("unique safe protected_inputs required")
    criteria = index.get("criteria")
    if not isinstance(criteria, list) or not criteria:
        raise ContractError("criteria required")
    seen = set()
    for item in criteria:
        if not isinstance(item, dict):
            raise ContractError("invalid criterion")
        ident = item.get("id")
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", ident) or ident in seen:
            raise ContractError("invalid or duplicate criterion ID")
        seen.add(ident)
        if not isinstance(item.get("interface"), str) or item.get("interface") not in {"browser", "api", "mcp", "cli", "integration", "manual"} or type(item.get("required")) is not bool:
            raise ContractError(f"{ident}: invalid interface or required flag")
        for field in ("description", "expected"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ContractError(f"{ident}: {field} required")
        checks = item.get("checks")
        if not isinstance(checks, list) or not checks:
            raise ContractError(f"{ident}: checks required")
        check_keys = set()
        for check in checks:
            if not isinstance(check, dict) or any(not isinstance(check.get(key), str) or not check[key].strip() for key in ("suite", "test_id")):
                raise ContractError(f"{ident}: invalid check reference")
            key = (check["suite"], check["test_id"])
            if key in check_keys:
                raise ContractError(f"{ident}: duplicate check reference")
            check_keys.add(key)
    checks = index.get("required_checks", [])
    if not isinstance(checks, list):
        raise ContractError("required_checks must be a list")
    seen_checks = set()
    for check in checks:
        if not isinstance(check, dict) or set(check) != {"suite", "test_id", "kind"} or any(not isinstance(check[k], str) or not check[k].strip() for k in check):
            raise ContractError("invalid required check")
        key = (check["suite"], check["test_id"], check["kind"])
        if key in seen_checks:
            raise ContractError("duplicate required check")
        seen_checks.add(key)
    if "code_review_required" in index and type(index["code_review_required"]) is not bool:
        raise ContractError("code_review_required must be boolean")
    return index


def _path(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute() or ".." in Path(name).parts or name == ".":
        raise ContractError(f"invalid protected path: {name!r}")
    root = Path(root).resolve(strict=True)
    path = root / name
    current = root
    for component in Path(name).parts:
        current = current / component
        if current.is_symlink():
            raise ContractError(f"symlinks are not supported as protected inputs: {name}")
    try:
        path.resolve(strict=False).relative_to(root)
    except (ValueError, RuntimeError):
        raise ContractError(f"protected path escapes project: {name}") from None
    return path


def snapshot(project, paths):
    root = Path(project).resolve(strict=True)
    if not isinstance(paths, list) or not paths or any(not isinstance(p, str) for p in paths) or len(paths) != len(set(paths)):
        raise ContractError("unique protected paths required")
    result = {}
    def visit(path):
        name = path.relative_to(root).as_posix()
        _path(root, name)
        if path.is_symlink():
            raise ContractError(f"symlinks are not supported as protected inputs: {name}")
        elif path.is_dir():
            result[name] = {"type": "directory"}
            for child in sorted(path.iterdir()):
                visit(child)
        elif path.is_file():
            result[name] = {"type": "file", "digest": digest(path.read_bytes())}
        else:
            raise ContractError(f"missing or unsupported protected input: {name}")
    for name in sorted(paths):
        visit(_path(root, name))
    return result


def freeze(project, index, paths):
    validate(index)
    inputs = snapshot(project, paths)
    if any(name not in inputs for name in index["protected_inputs"]):
        raise ContractError("lock omits declared protected input")
    payload = {"schema_version": 1, "contract_revision": index["contract_revision"], "acceptance_digest": digest(canonical(index)), "paths": sorted(paths), "inputs": inputs}
    return {**payload, "digest": digest(canonical(payload))}


def verify(project, index, lock):
    if not isinstance(lock, dict):
        raise ContractError("invalid lock")
    current = freeze(project, index, lock.get("paths"))
    if current != lock:
        raise ContractError("protected acceptance inputs or contract changed")
    return True
