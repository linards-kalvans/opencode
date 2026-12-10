import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from delivery import contract, gate

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / 'examples/delivery-demo'
spec = importlib.util.spec_from_file_location('delivery_demo', DEMO / 'run_demo.py')
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)

def copy_demo(tmp_path):
    for name in ('acceptance', 'browser', 'api', 'fixtures'):
        shutil.copytree(DEMO / name, tmp_path / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    shutil.copy2(DEMO / 'run_demo.py', tmp_path / 'run_demo.py')
    return tmp_path

def test_contract_maps_real_cases_and_structure():
    index = contract.validate(json.loads((DEMO / 'acceptance/index.json').read_text()))
    assert (DEMO / 'fixtures/data.json').is_file()
    for suite in ('browser', 'api'):
        source = (DEMO / 'acceptance' / f'{suite}_cases.py').read_text()
        for criterion in index['criteria']:
            if criterion['interface'] == suite:
                assert f"def {criterion['checks'][0]['test_id']}():" in source

def test_real_api_baseline_and_candidate(tmp_path):
    root = copy_demo(tmp_path)
    expected = ['test_api_create_list', 'test_api_reject_duplicate', 'test_api_reject_invalid']
    app = root / 'browser/app.py'
    candidate = app.read_bytes()
    app.write_bytes(subprocess.check_output(['git', 'show', demo.BASELINE + ':examples/delivery-demo/browser/app.py'], cwd=ROOT))
    baseline = demo.execute(root, 'api', 'baseline', expected)
    assert baseline['status'] == 'failed'
    assert gate.junit(baseline['report']) == {'test_api_create_list': 'passed', 'test_api_reject_duplicate': 'failed', 'test_api_reject_invalid': 'failed'}
    app.write_bytes(candidate)
    current = demo.execute(root, 'api', 'current', expected)
    assert current['status'] == 'passed'

def test_frozen_inputs_reject_changes(tmp_path):
    root = copy_demo(tmp_path)
    index = json.loads((root / 'acceptance/index.json').read_text())
    lock = contract.freeze(root, index, demo.PATHS)
    file = root / 'acceptance/api_cases.py'
    original = file.read_bytes()
    file.write_bytes(original + b'\n# change\n')
    with pytest.raises(contract.ContractError):
        contract.verify(root, index, lock)
    file.write_bytes(original)
    assert contract.verify(root, index, lock)

def test_capability_and_empty_reports_fail_closed(tmp_path):
    report = tmp_path / 'report.xml'
    assert demo.classify(report, 0, ['test_a']) == 'blocked'
    report.write_text('<testsuite/>')
    assert demo.classify(report, 0, ['test_a']) == 'blocked'
    report.write_text('<testsuite><testcase name="test_a"><failure>BrowserType.launch: unavailable</failure></testcase></testsuite>')
    assert demo.classify(report, 1, ['test_a']) == 'blocked'
    report.write_text('<testsuite><testcase name="test_a"><failure>assertion failed</failure></testcase></testsuite>')
    assert demo.classify(report, 1, ['test_a']) == 'failed'
    report.write_text('<testsuite><testcase name="test_a"/></testsuite>')
    assert demo.classify(report, 0, ['test_a']) == 'passed'
