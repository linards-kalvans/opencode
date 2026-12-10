import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from delivery import contract


def run_git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, text=True).stdout.strip()


def invoke(root, *args):
    return subprocess.run([sys.executable, '-m', 'delivery.gate', *args, '--root', str(root)], cwd=ROOT, capture_output=True, text=True)


def put(path, data):
    path.write_text(json.dumps(data))


def setup_delivery(tmp_path):
    run_git(tmp_path, 'init', '-b', 'fixture')
    run_git(tmp_path, 'config', 'user.email', 'fixture@example.invalid')
    run_git(tmp_path, 'config', 'user.name', 'Fixture')
    (tmp_path / '.gitignore').write_text('.delivery/\n')
    (tmp_path / 'acceptance').mkdir()
    (tmp_path / 'acceptance' / 'test.py').write_text('assert True\n')
    run_git(tmp_path, 'add', '.')
    run_git(tmp_path, 'commit', '-m', 'fixture')
    head = run_git(tmp_path, 'rev-parse', 'HEAD')
    d = tmp_path / '.delivery' / 'example'
    (d / 'evidence').mkdir(parents=True)
    index = {'schema_version': 1, 'deliverable_id': 'example', 'contract_revision': 1,
             'approval_policy': 'material', 'approval_status': 'authorized', 'material_ambiguity': False,
             'criteria': [{'id': 'AC-1', 'description': 'works', 'expected': 'works', 'interface': 'cli',
                           'required': True, 'checks': [{'suite': 'acceptance', 'test_id': 'test_ok'}]}]}
    record = {'schema_version': 1, 'delivery_id': 'example', 'status': 'final_review', 'next_action': 'verify',
              'attempts': {'repair_rounds': {}, 'transient_retries': {}},
              'git': {'base_commit': head, 'branch': 'fixture', 'candidate_commit': head}, 'evidence': ['run', 'review']}
    put(d / 'acceptance.json', index)
    put(d / 'state.json', record)
    assert invoke(tmp_path, 'freeze', 'example', '--role', 'dev-lead', '--path', 'acceptance').returncode == 0
    report = d / 'evidence' / 'report.xml'
    report.write_text('<testsuite><testcase name="test_ok"/></testsuite>')
    common = {'candidate_commit': head, 'contract_revision': 1, 'contract_digest': contract.digest(contract.canonical(index)),
              'evaluator': 'independent evaluator', 'findings': []}
    put(d / 'evidence' / 'run.json', {**common, 'kind': 'junit', 'independent': True, 'suite': 'acceptance',
        'command': 'test runner', 'working_directory': '.', 'started_at': 'start', 'finished_at': 'end',
        'environment': 'fixture', 'exit_code': 0, 'report': '.delivery/example/evidence/report.xml',
        'report_digest': contract.digest(report.read_bytes())})
    put(d / 'evidence' / 'review.json', {**common, 'kind': 'review', 'result': 'passed'})
    return d


def test_gate_and_dirty_or_changed_inputs(tmp_path):
    d = setup_delivery(tmp_path)
    before = (d / 'state.json').read_bytes()
    (tmp_path / 'acceptance' / 'new.py').write_text('pass')
    result = invoke(tmp_path, 'gate', 'example')
    assert result.returncode != 0
    assert (d / 'state.json').read_bytes() == before
    (tmp_path / 'acceptance' / 'new.py').unlink()
    result = invoke(tmp_path, 'gate', 'example')
    assert result.returncode != 0
    assert 'verification unavailable' in result.stderr
    assert (d / 'state.json').read_bytes() == before
    assert invoke(tmp_path, 'gate', 'example').returncode != 0


def test_gate_rejects_skipped_and_tampered_evidence(tmp_path):
    d = setup_delivery(tmp_path)
    report = d / 'evidence' / 'report.xml'
    report.write_text('<testsuite><testcase name="test_ok"><skipped/></testcase></testsuite>')
    manifest = json.loads((d / 'evidence' / 'run.json').read_text())
    manifest['report_digest'] = contract.digest(report.read_bytes())
    put(d / 'evidence' / 'run.json', manifest)
    before = (d / 'state.json').read_bytes()
    assert invoke(tmp_path, 'gate', 'example').returncode != 0
    assert (d / 'state.json').read_bytes() == before


def test_freeze_requires_owner_and_amendment(tmp_path):
    d = setup_delivery(tmp_path)
    before = (d / 'acceptance-lock.json').read_bytes()
    assert invoke(tmp_path, 'freeze', 'example', '--role', 'delivery-engineer', '--path', 'acceptance').returncode != 0
    assert invoke(tmp_path, 'freeze', 'example', '--role', 'dev-lead', '--path', 'acceptance').returncode != 0
    assert (d / 'acceptance-lock.json').read_bytes() == before
    index = json.loads((d / 'acceptance.json').read_text())
    index['contract_revision'] = 2
    put(d / 'acceptance.json', index)
    assert invoke(tmp_path, 'freeze', 'example', '--role', 'dev-lead', '--path', 'acceptance', '--reason', 'Correct test').returncode == 0
    assert json.loads((d / 'state.json').read_text())['evidence'] == []
