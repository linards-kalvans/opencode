import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from delivery.contract import ContractError, freeze, validate, verify
from delivery import contract as contract_module


@pytest.fixture
def contract():
    return {"schema_version": 1, "deliverable_id": "example", "contract_revision": 1,
            "approval_policy": "material", "approval_status": "authorized", "material_ambiguity": False, "protected_inputs": ["acceptance"],
            "criteria": [{"id": "AC-01", "description": "create", "expected": "created",
                          "interface": "api", "required": True,
                          "checks": [{"suite": "acceptance", "test_id": "create"}]}]}


def test_contract_validation(contract):
    validate(contract)
    for change in (lambda x: x.update(approval_status="pending"),
                   lambda x: x.update(material_ambiguity=True),
                   lambda x: x["criteria"].append(copy.deepcopy(x["criteria"][0])),
                   lambda x: x["criteria"][0].update(checks=[]),
                   lambda x: x["criteria"][0].update(expected="")):
        value = copy.deepcopy(contract)
        change(value)
        with pytest.raises(ContractError):
            validate(value)


def test_lock_detects_changes_additions_deletions_and_allows_developer_tests(tmp_path, contract):
    protected = tmp_path / "acceptance"
    protected.mkdir()
    test = protected / "test.py"
    test.write_text("assert True\n")
    lock = freeze(tmp_path, contract, ["acceptance"])
    (tmp_path / "test_unit.py").write_text("assert True\n")
    assert verify(tmp_path, contract, lock)
    for mutation in (lambda: test.write_text("assert False\n"),
                     lambda: (protected / "extra.py").write_text("pass\n"),
                     lambda: test.unlink()):
        mutation()
        with pytest.raises(ContractError):
            verify(tmp_path, contract, lock)
        test.write_text("assert True\n")
        (protected / "extra.py").unlink(missing_ok=True)
    contract["contract_revision"] += 1
    with pytest.raises(ContractError):
        verify(tmp_path, contract, lock)


def test_rejects_escape_and_missing(tmp_path, contract):
    (tmp_path / "escape").symlink_to(tmp_path.parent)
    for path in ("../outside", "/etc/passwd", "escape", "missing"):
        with pytest.raises(ContractError):
            freeze(tmp_path, contract, [path])


def test_rejects_malformed_and_internal_symlink_ancestor(tmp_path, contract):
    for key, value in (("schema_version", True), ("approval_policy", [])):
        value_contract = copy.deepcopy(contract)
        value_contract[key] = value
        with pytest.raises(ContractError):
            validate(value_contract)
    contract["criteria"][0]["interface"] = []
    with pytest.raises(ContractError):
        validate(contract)
    contract["criteria"][0]["interface"] = "api"
    (tmp_path / "real").mkdir()
    (tmp_path / "real" / "test.py").write_text("pass")
    (tmp_path / "link").symlink_to(tmp_path / "real")
    with pytest.raises(ContractError):
        freeze(tmp_path, contract, ["link/test.py"])
    with pytest.raises(ContractError):
        freeze(tmp_path, contract, [[]])


def test_protected_path_accepts_symlinked_project_root(tmp_path):
    real = tmp_path / "real"
    (real / "evidence").mkdir(parents=True)
    (real / "evidence" / "report.json").write_text("{}")
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)
    assert contract_module._path(alias, "evidence/report.json") == real.resolve() / "evidence" / "report.json"


def test_lock_requires_declared_runner_and_fixture(tmp_path, contract):
    for name in ('runner.py', 'fixtures/data.json', 'unrelated'):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('fixture')
    contract['protected_inputs'] = ['runner.py', 'fixtures/data.json']
    for paths in (['unrelated'], ['runner.py'], ['fixtures']):
        with pytest.raises(ContractError, match='omits'):
            freeze(tmp_path, contract, paths)
    freeze(tmp_path, contract, ['runner.py', 'fixtures'])
    for paths in ([], ['../runner.py'], ['runner.py', 'runner.py'], ['fixtures/./data.json']):
        contract['protected_inputs'] = paths
        with pytest.raises(ContractError):
            validate(contract)
