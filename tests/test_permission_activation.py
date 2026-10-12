import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "activation", Path(__file__).resolve().parents[1] / "runtime/activate-kimaki-permission-patch.py"
)
activation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(activation)


@pytest.mark.parametrize("endpoint", ["/session/status", "/permission", "/question"])
def test_active_work_or_pending_prompt_blocks_restart(endpoint):
    assert not activation.all_idle(["/tmp/project"], lambda path, directory: ["pending"] if path == endpoint else [])


def test_all_scopes_must_be_idle():
    assert not activation.all_idle(["first", "second"], lambda path, directory: ["busy"] if directory == "second" else [])
    assert activation.all_idle(["first", "second"], lambda path, directory: [])
