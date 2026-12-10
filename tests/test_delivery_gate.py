import json
import subprocess
import sys
import pytest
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
             'approval_policy': 'material', 'approval_status': 'authorized', 'material_ambiguity': False, 'protected_inputs': ['acceptance'],
             'criteria': [{'id': 'AC-1', 'description': 'works', 'expected': 'works', 'interface': 'cli',
                           'required': True, 'checks': [{'suite': 'acceptance', 'test_id': 'test_ok'}]}]}
    record = {'schema_version': 1, 'delivery_id': 'example', 'status': 'final_review', 'next_action': 'verify',
              'budgets': {'schema_version': 1, 'max_slices_per_run': 6, 'max_repair_rounds_per_slice': 3, 'max_transient_retries_per_operation': 2}, 'run': {'id': 'initial', 'slices_completed': 0}, 'attempts': {'repair_rounds': {}, 'transient_retries': {}},
              'git': {'base_commit': head, 'branch': 'fixture', 'candidate_commit': head}, 'evidence': ['run', 'evaluation', 'review']}
    put(d / 'acceptance.json', index)
    put(d / 'state.json', record)
    assert invoke(tmp_path, 'freeze', 'example', '--role', 'dev-lead', '--path', 'acceptance').returncode == 0
    report = d / 'evidence' / 'report.xml'
    report.write_text('<testsuite><testcase name="test_ok"/></testsuite>')
    artifact = '.delivery/example/evidence/report.xml'
    common = {'schema_version': 1, 'candidate_commit': head, 'branch': 'fixture', 'contract_revision': 1,
              'contract_digest': contract.digest(contract.canonical(index)), 'findings': [],
              'command': 'fixture command', 'working_directory': '.', 'environment': 'fixture', 'suite': 'acceptance',
              'started_at': '2026-01-01T00:00:00Z', 'finished_at': '2026-01-01T00:00:01Z', 'duration_seconds': 1,
              'exit_code': 0, 'artifacts': [{'path': artifact, 'digest': contract.digest(report.read_bytes())}]}
    put(d / 'evidence' / 'run.json', {**common, 'evidence_id': 'run', 'kind': 'junit',
        'evaluator': {'identity': 'runner', 'role': 'acceptance-engineer'}, 'check_kind': 'acceptance', 'report': artifact,
        'counts': {'discovered': 1, 'passed': 1, 'failed': 0, 'skipped': 0}})
    put(d / 'evidence' / 'evaluation.json', {**common, 'evidence_id': 'evaluation', 'kind': 'functional-evaluation',
        'evaluator': {'identity': 'evaluator', 'role': 'functional-evaluator'}, 'result': 'passed', 'independent': True})
    put(d / 'evidence' / 'review.json', {**common, 'evidence_id': 'review', 'kind': 'review',
        'evaluator': {'identity': 'reviewer', 'role': 'code-reviewer'}, 'result': 'passed', 'independent': True})
    return d


def update(path, **values):
    data = json.loads(path.read_text())
    data.update(values)
    put(path, data)


def assert_rejected(root, d):
    before = (d / 'state.json').read_bytes()
    result = invoke(root, 'gate', 'example')
    assert result.returncode != 0, result.stdout
    assert (d / 'state.json').read_bytes() == before
    return result


def test_positive_and_delivery(tmp_path):
    d = setup_delivery(tmp_path)
    assert invoke(tmp_path, 'gate', 'example').returncode == 0
    record = json.loads((d / 'state.json').read_text())
    assert record['status'] == 'verified'
    assert record['verified_candidate_commit'] == run_git(tmp_path, 'rev-parse', 'HEAD')
    assert_rejected(tmp_path, d)
    before = (d / 'state.json').read_bytes()
    assert invoke(tmp_path, 'mark-delivered', 'example').returncode != 0
    assert (d / 'state.json').read_bytes() == before
    report = d / 'evidence' / 'integration.json'
    put(report, {'identifier': 'PR 42', 'type': 'pr', 'result': 'open', 'candidate_commit': record['verified_candidate_commit']})
    result = invoke(tmp_path, 'mark-delivered', 'example', '--integration', 'PR 42', '--artifact',
                    '.delivery/example/evidence/integration.json', '--digest', contract.digest(report.read_bytes()))
    assert result.returncode == 0, result.stderr
    record = json.loads((d / 'state.json').read_text())
    assert record['status'] == 'delivered' and record['integration']['identifier'] == 'PR 42'


def test_status_only_and_direct_delivery_rejected(tmp_path):
    d = setup_delivery(tmp_path)
    update(d / 'state.json', status='verified')
    before = (d / 'state.json').read_bytes()
    report = d / 'evidence' / 'report.xml'
    assert invoke(tmp_path, 'mark-delivered', 'example', '--integration', 'PR 42', '--artifact',
                  '.delivery/example/evidence/report.xml', '--digest', contract.digest(report.read_bytes())).returncode != 0
    assert (d / 'state.json').read_bytes() == before
    update(d / 'state.json', status='delivered')
    assert_rejected(tmp_path, d)


@pytest.mark.parametrize('case', ['pending', 'duplicate_mapping', 'missing_mapping', 'required_check', 'count',
    'zero', 'malformed', 'tamper', 'skipped', 'failed', 'stale_candidate', 'stale_contract',
    'no_evaluation', 'blocking_review', 'dirty', 'protected', 'artifact_escape'])
def test_fail_closed(tmp_path, case):
    d = setup_delivery(tmp_path)
    index_path = d / 'acceptance.json'
    index = json.loads(index_path.read_text())
    run = d / 'evidence' / 'run.json'
    report = d / 'evidence' / 'report.xml'
    if case == 'pending':
        index['approval_status'] = 'pending'
    elif case == 'duplicate_mapping':
        index['criteria'][0]['checks'].append(index['criteria'][0]['checks'][0].copy())
    elif case == 'missing_mapping':
        index['criteria'][0]['checks'][0]['test_id'] = 'missing'
    elif case == 'required_check':
        index['required_checks'] = [{'suite': 'security', 'test_id': 'scan', 'kind': 'security'}]
    if case in ('pending', 'duplicate_mapping', 'missing_mapping', 'required_check'):
        put(index_path, index)
        if case in ('missing_mapping', 'required_check'):
            index['contract_revision'] += 1
            put(index_path, index)
            assert invoke(tmp_path, 'freeze', 'example', '--role', 'dev-lead', '--path', 'acceptance', '--reason', 'change').returncode == 0
            update(d / 'state.json', status='final_review', evidence=['run', 'evaluation', 'review'])
            for name in ('run', 'evaluation', 'review'):
                update(d / 'evidence' / (name + '.json'), contract_revision=2, contract_digest=contract.digest(contract.canonical(index)))
    elif case == 'count': update(run, counts={'discovered': 2, 'passed': 2, 'failed': 0, 'skipped': 0})
    elif case in ('zero', 'malformed', 'skipped', 'failed', 'tamper'):
        report.write_text({'zero': '<testsuite/>', 'malformed': '<testsuite', 'skipped': '<testsuite><testcase name="test_ok"><skipped/></testcase></testsuite>', 'failed': '<testsuite><testcase name="test_ok"><failure/></testcase></testsuite>', 'tamper': 'tampered'}[case])
        if case != 'tamper':
            for name in ('run', 'evaluation', 'review'):
                f = d / 'evidence' / (name + '.json')
                manifest = json.loads(f.read_text())
                manifest['artifacts'][0]['digest'] = contract.digest(report.read_bytes())
                if name == 'run' and case in ('skipped', 'failed'):
                    manifest['counts'] = {'discovered': 1, 'passed': 0, 'failed': int(case == 'failed'), 'skipped': int(case == 'skipped')}
                put(f, manifest)
    elif case == 'stale_candidate': update(run, candidate_commit='bad')
    elif case == 'stale_contract': update(run, contract_digest='bad')
    elif case == 'no_evaluation': update(d / 'state.json', evidence=['run', 'review'])
    elif case == 'blocking_review': update(d / 'evidence' / 'review.json', findings=[{'severity': 'blocking', 'description': 'defect'}])
    elif case == 'dirty': (tmp_path / 'acceptance' / 'test.py').write_text('changed')
    elif case == 'protected': (tmp_path / 'acceptance' / 'new.py').write_text('new')
    elif case == 'artifact_escape': update(run, artifacts=[{'path': '../outside', 'digest': 'bad'}])
    assert_rejected(tmp_path, d)


def test_manual_evidence(tmp_path):
    d = setup_delivery(tmp_path)
    index = json.loads((d / 'acceptance.json').read_text())
    index['criteria'].append({'id': 'AC-2', 'description': 'manual', 'expected': 'ok', 'interface': 'manual', 'required': True, 'checks': [{'suite': 'manual', 'test_id': 'review'}]})
    index['contract_revision'] = 2
    put(d / 'acceptance.json', index)
    assert invoke(tmp_path, 'freeze', 'example', '--role', 'dev-lead', '--path', 'acceptance', '--reason', 'manual').returncode == 0
    update(d / 'state.json', status='final_review', evidence=['run', 'evaluation', 'review'])
    for name in ('run', 'evaluation', 'review'):
        update(d / 'evidence' / (name + '.json'), contract_revision=2, contract_digest=contract.digest(contract.canonical(index)))
    assert_rejected(tmp_path, d)
    manual = json.loads((d / 'evidence' / 'review.json').read_text())
    manual.update(evidence_id='manual', kind='manual', criterion='AC-2', reviewer='reviewer', observed_result='passed')
    put(d / 'evidence' / 'manual.json', manual)
    update(d / 'state.json', evidence=['run', 'evaluation', 'review', 'manual'])
    assert_rejected(tmp_path, d)
    update(d / 'evidence' / 'manual.json', observed_at='2026-01-01T00:00:01Z')
    assert invoke(tmp_path, 'gate', 'example').returncode == 0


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


def test_developer_test_outside_protected_directory(tmp_path):
    d = setup_delivery(tmp_path)
    (tmp_path / 'developer_test.py').write_text('assert True\n')
    run_git(tmp_path, 'add', 'developer_test.py')
    run_git(tmp_path, 'commit', '-m', 'developer test')
    head = run_git(tmp_path, 'rev-parse', 'HEAD')
    record = json.loads((d / 'state.json').read_text())
    record['git']['candidate_commit'] = head
    put(d / 'state.json', record)
    for name in ('run', 'evaluation', 'review'):
        update(d / 'evidence' / (name + '.json'), candidate_commit=head)
    result = invoke(tmp_path, 'gate', 'example')
    assert result.returncode == 0, result.stderr


def test_lock_rechecked_after_evidence(tmp_path, monkeypatch):
    from delivery import gate
    d = setup_delivery(tmp_path)
    (tmp_path / '.git' / 'info' / 'exclude').write_text('acceptance/new.py\n')
    before = (d / 'state.json').read_bytes()
    original = gate.evidence
    def change_lock(*args):
        original(*args)
        (tmp_path / 'acceptance' / 'new.py').write_text('changed')
    monkeypatch.setattr(gate, 'evidence', change_lock)
    with pytest.raises(contract.ContractError):
        gate.gate(tmp_path, d)
    assert (d / 'state.json').read_bytes() == before


def test_required_check_and_shared_selector(tmp_path):
    d = setup_delivery(tmp_path)
    index = json.loads((d / 'acceptance.json').read_text())
    second = dict(index['criteria'][0], id='AC-2')
    index['criteria'].append(second)
    index['required_checks'] = [{'suite': 'acceptance', 'test_id': 'test_ok', 'kind': 'acceptance'}]
    index['contract_revision'] = 2
    put(d / 'acceptance.json', index)
    assert invoke(tmp_path, 'freeze', 'example', '--role', 'dev-lead', '--path', 'acceptance', '--reason', 'checks').returncode == 0
    update(d / 'state.json', status='final_review', evidence=['run', 'evaluation', 'review'])
    for name in ('run', 'evaluation', 'review'):
        update(d / 'evidence' / (name + '.json'), contract_revision=2, contract_digest=contract.digest(contract.canonical(index)))
    result = invoke(tmp_path, 'gate', 'example')
    assert result.returncode == 0, result.stderr

@pytest.mark.parametrize('xml', [
    '<testsuite><testcase name="test_ok"/><testcase name="extra"><failure/></testcase></testsuite>',
    '<testsuite><testcase name="test_ok"/><testcase name="extra"><skipped/></testcase></testsuite>',
    '<testsuite><testcase name="test_ok"/><error/></testsuite>',
    '<testsuite tests="2"><testcase name="test_ok"/></testsuite>',
    '<testsuites tests="2"><testsuite tests="1"><testcase name="test_ok"/></testsuite></testsuites>',
    '<testsuite><testcase name="test_ok"/><testcase name="test_ok"/></testsuite>',
    '<testsuites><testcase name="test_ok"/></testsuites>',
])
def test_junit_rejects_bad_reports_at_gate(tmp_path, xml):
    d = setup_delivery(tmp_path)
    report = d / 'evidence' / 'report.xml'
    report.write_text(xml)
    for name in ('run', 'evaluation', 'review'):
        manifest = json.loads((d / 'evidence' / (name + '.json')).read_text())
        manifest['artifacts'][0]['digest'] = contract.digest(report.read_bytes())
        if name == 'run':
            manifest['counts'] = {'discovered': 2, 'passed': 1, 'failed': int('<failure' in xml), 'skipped': int('<skipped' in xml)}
        put(d / 'evidence' / (name + '.json'), manifest)
    assert_rejected(tmp_path, d)


def test_junit_clean_declared_totals(tmp_path):
    from delivery import gate
    report = tmp_path / 'report.xml'
    report.write_text('<testsuites tests="1" failures="0" errors="0" skipped="0"><testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="ok"/></testsuite></testsuites>')
    assert gate.junit(report) == {'ok': 'passed'}


def test_junit_allows_metadata_and_rejects_nested_suite_outcome(tmp_path):
    from delivery import gate
    report = tmp_path / 'report.xml'
    report.write_text('<testsuite><properties><property name="x" value="y"/></properties><testcase name="ok"><properties><property name="x" value="y"/></properties><system-out>output</system-out></testcase></testsuite>')
    assert gate.junit(report) == {'ok': 'passed'}
    report.write_text('<testsuite><properties><property name="x"><failure/></property></properties><testcase name="ok"/></testsuite>')
    with pytest.raises(gate.GateError):
        gate.junit(report)


@pytest.mark.parametrize('child', [
    '<foo><failure/></foo>', '<foo/>', '<system-out><failure/></system-out>',
    '<properties><property name="x"><skipped/></property></properties>',
    '<failure><error/></failure>', '<system-err><testcase name="hidden"/></system-err>',
])
def test_junit_rejects_unknown_and_nested_children(tmp_path, child):
    from delivery import gate
    report = tmp_path / 'report.xml'
    report.write_text(f'<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="ok">{child}</testcase></testsuite>')
    with pytest.raises(gate.GateError):
        gate.junit(report)


def test_identity_rejects_untracked_runtime_but_allows_ignored(tmp_path):
    from delivery import gate
    d = setup_delivery(tmp_path)
    record = json.loads((d / 'state.json').read_text())
    (d / 'runtime_config.py').write_text('ENABLED = True\n')
    assert gate.identity(tmp_path, record) == record['git']['candidate_commit']
    (tmp_path / 'runtime_config.py').write_text('ENABLED = True\n')
    with pytest.raises(gate.GateError):
        gate.identity(tmp_path, record)


@pytest.mark.parametrize('change', ['staged', 'renamed', 'deleted'])
def test_identity_rejects_tracked_changes(tmp_path, change):
    from delivery import gate
    d = setup_delivery(tmp_path)
    record = json.loads((d / 'state.json').read_text())
    if change == 'staged':
        (tmp_path / 'acceptance' / 'test.py').write_text('changed\n')
        run_git(tmp_path, 'add', 'acceptance/test.py')
    elif change == 'renamed':
        run_git(tmp_path, 'mv', 'acceptance/test.py', 'acceptance/renamed.py')
    else:
        (tmp_path / 'acceptance' / 'test.py').unlink()
    with pytest.raises(gate.GateError):
        gate.identity(tmp_path, record)


def test_identity_rejects_dirty_submodule_even_when_ignored(tmp_path):
    from delivery import gate
    d = setup_delivery(tmp_path)
    dependency = tmp_path.parent / (tmp_path.name + '-dependency')
    dependency.mkdir()
    run_git(dependency, 'init', '-b', 'main')
    run_git(dependency, 'config', 'user.email', 'fixture@example.invalid')
    run_git(dependency, 'config', 'user.name', 'Fixture')
    (dependency / 'runtime.py').write_text('ENABLED = True\n')
    run_git(dependency, 'add', '.')
    run_git(dependency, 'commit', '-m', 'dependency')
    run_git(tmp_path, '-c', 'protocol.file.allow=always', 'submodule', 'add', str(dependency), 'dep')
    run_git(tmp_path, 'commit', '-m', 'add dependency')
    record = json.loads((d / 'state.json').read_text())
    record['git']['candidate_commit'] = run_git(tmp_path, 'rev-parse', 'HEAD')
    assert gate.identity(tmp_path, record) == record['git']['candidate_commit']
    run_git(tmp_path, 'config', 'submodule.dep.ignore', 'all')
    (tmp_path / 'dep' / 'runtime.py').write_text('ENABLED = False\n')
    assert run_git(tmp_path, 'status', '--porcelain') == ''
    with pytest.raises(gate.GateError):
        gate.identity(tmp_path, record)


@pytest.mark.parametrize('effect', [{'commit': {'status': 'pending'}}, {'commit': {'status': 'unknown'}}, [], {'commit': None}])
def test_side_effects_block_gate_and_delivery(tmp_path, effect):
    d = setup_delivery(tmp_path)
    update(d / 'state.json', side_effects=effect)
    assert_rejected(tmp_path, d)
    update(d / 'state.json', side_effects={})
    assert invoke(tmp_path, 'gate', 'example').returncode == 0
    update(d / 'state.json', side_effects=effect)
    artifact = d / 'evidence' / 'integration.json'
    put(artifact, {'identifier': 'x', 'type': 'commit', 'result': 'done', 'candidate_commit': run_git(tmp_path, 'rev-parse', 'HEAD')})
    result = invoke(tmp_path, 'mark-delivered', 'example', '--integration', 'x', '--artifact', '.delivery/example/evidence/integration.json', '--digest', contract.digest(artifact.read_bytes()))
    assert result.returncode != 0


@pytest.mark.parametrize('name', ['review', 'evaluation'])
def test_wrong_independent_role(tmp_path, name):
    d = setup_delivery(tmp_path)
    update(d / 'evidence' / (name + '.json'), evaluator={'identity': 'someone', 'role': 'delivery-engineer'})
    assert_rejected(tmp_path, d)


def test_evidence_swap_during_validation_blocks_gate(tmp_path, monkeypatch):
    from delivery import gate
    d = setup_delivery(tmp_path)
    original = gate.locked_inputs
    calls = 0
    def swap(root, directory, index, record):
        nonlocal calls
        result = original(root, directory, index, record)
        calls += 1
        if calls == 2:
            (d / 'evidence' / 'report.xml').write_text('swapped')
        return result
    monkeypatch.setattr(gate, 'locked_inputs', swap)
    with pytest.raises(ValueError):
        gate.gate(tmp_path, d)
    assert json.loads((d / 'state.json').read_text())['status'] == 'final_review'
