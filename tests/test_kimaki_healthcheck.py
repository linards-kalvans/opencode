import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

spec = importlib.util.spec_from_file_location(
    "healthcheck", Path(__file__).resolve().parents[1] / "runtime/kimaki-healthcheck.py"
)
healthcheck = importlib.util.module_from_spec(spec)
spec.loader.exec_module(healthcheck)


@pytest.mark.parametrize("body, expected", [('{"healthy":true}', True), ('{"healthy":false}', False), ('{}', False), ('<html>', False)])
def test_health_requires_valid_payload(monkeypatch, body, expected):
    response = MagicMock()
    response.status = 200
    response.read.return_value = body
    response.__enter__.return_value = response
    monkeypatch.setattr(healthcheck, "urlopen", lambda *args, **kwargs: response)
    assert healthcheck.healthy() is expected


@pytest.mark.parametrize("probes, restart", [([True], False), ([False, True], False), ([False, False], True)])
def test_only_repeated_failure_restarts(monkeypatch, tmp_path, probes, restart):
    results = iter(probes)
    monkeypatch.setattr(healthcheck, "healthy", lambda: next(results))
    monkeypatch.setattr(healthcheck.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(healthcheck, "STATE", tmp_path / "last-restart")
    run = MagicMock(return_value=SimpleNamespace(returncode=0))
    monkeypatch.setattr(healthcheck.subprocess, "run", run)
    healthcheck.main()
    assert (run.call_count == 2) is restart
    if restart:
        assert run.call_args.args[0] == ["systemctl", "--user", "restart", "kimaki.service"]


def test_cooldown_prevents_restart(monkeypatch, tmp_path):
    state = tmp_path / "last-restart"
    state.write_text(str(healthcheck.time.time()))
    monkeypatch.setattr(healthcheck, "STATE", state)
    monkeypatch.setattr(healthcheck, "healthy", lambda: False)
    monkeypatch.setattr(healthcheck.time, "sleep", lambda seconds: None)
    run = MagicMock(return_value=SimpleNamespace(returncode=0))
    monkeypatch.setattr(healthcheck.subprocess, "run", run)
    healthcheck.main()
    assert run.call_count == 1
