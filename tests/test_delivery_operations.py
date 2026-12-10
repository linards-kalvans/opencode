import json
import subprocess
import sys

import pytest

from delivery import contract, operations, state
from test_delivery_gate import setup_delivery, put, update, ROOT


def data(path):
    return json.loads(path.read_text())


@pytest.mark.parametrize('action,key,limit', [('slice', 'S01', 'max_slices_per_run'),
    ('repair', 'S01', 'max_repair_rounds_per_slice'), ('retry', 'build', 'max_transient_retries_per_operation')])
def test_budget_persists_and_stops(tmp_path, action, key, limit):
    d = setup_delivery(tmp_path)
    update(d / 'state.json', status='implementing', next_action='continue work')
    for number in range(data(d / 'state.json')['budgets'][limit]):
        operations.account(d, action, f'S{number}' if action == 'slice' else key)
    result = operations.account(d, action, 'extra' if action == 'slice' else key)
    assert result['status'] == 'paused' and limit in result['blocker']
    before = (d / 'state.json').read_bytes()
    with pytest.raises(state.StateError):
        operations.account(d, action, key)
    with pytest.raises(state.StateError, match='exhausted'):
        operations.resume(tmp_path, d)
    assert (d / 'state.json').read_bytes() == before
    if action == 'slice':
        operations.account(d, 'run-start', 'second')
        assert operations.resume(tmp_path, d)['run']['id'] == 'second'


def test_invalid_counters_and_direct_resume(tmp_path):
    d = setup_delivery(tmp_path)
    record = data(d / 'state.json')
    for value in (-1, True, 999):
        record['run']['slices_completed'] = value
        with pytest.raises(state.StateError):
            state.validate(record)
    record['run']['slices_completed'] = 0
    record = state.transition(record, 'paused', 'resume', 'interrupted')
    with pytest.raises(state.StateError, match='reconciliation'):
        state.transition(record, 'final_review', 'verify')


def test_interruption_reconcile_and_readonly_status(tmp_path):
    d = setup_delivery(tmp_path)
    path = d / 'state.json'
    update(path, status='repairing', next_action='apply repair once', side_effects={'commit': {'status': 'complete'}})
    operations.account(d, 'repair', 'S01')
    record = state.transition(data(path), 'paused', 'resume repair', 'interrupted')
    state.write(path, record)
    before = {p: p.read_bytes() for p in d.rglob('*') if p.is_file()}
    for _ in range(2):
        result = subprocess.run([sys.executable, '-m', 'delivery.fallback', 'status', 'example', '--root', str(tmp_path)], cwd=ROOT, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)['budgets']['max_slices_per_run'] == 6
    assert before == {p: p.read_bytes() for p in d.rglob('*') if p.is_file()}
    restored = operations.resume(tmp_path, d)
    assert restored['status'] == 'repairing' and restored['next_action'] == 'apply repair once'
    assert restored['attempts']['repair_rounds']['S01'] == 1
    assert restored['side_effects']['commit']['status'] == 'complete'
    # The helper returns the next action; it does not execute external side effects.
    record = state.transition(restored, 'paused', 'resume', 'interrupted')
    record['side_effects']['repair'] = {'status': 'pending'}
    state.write(path, record)
    before = path.read_bytes()
    with pytest.raises(ValueError, match='pending'):
        operations.resume(tmp_path, d)
    assert path.read_bytes() == before


def test_ingest_and_rejections(tmp_path):
    d = setup_delivery(tmp_path)
    path = d / 'state.json'
    update(path, evidence=[])
    manifest = data(d / 'evidence' / 'run.json')
    manifest['evidence_id'] = 'new'
    record = operations.ingest(tmp_path, d, manifest)
    assert record['evidence'] == ['new']
    before = path.read_bytes()
    with pytest.raises(ValueError, match='duplicate'):
        operations.ingest(tmp_path, d, manifest)
    manifest.update(evidence_id='stale', candidate_commit='bad')
    with pytest.raises(ValueError, match='stale'):
        operations.ingest(tmp_path, d, manifest)
    assert path.read_bytes() == before and not (d / 'evidence' / 'stale.json').exists()


def test_junit_ingestion(tmp_path):
    d = setup_delivery(tmp_path)
    path = d / 'state.json'
    update(path, evidence=[])
    manifest = data(d / 'evidence' / 'run.json')
    manifest['evidence_id'] = 'new'
    report = tmp_path / 'real.xml'
    report.write_text('<testsuite><testcase name="real"/><testcase name="skip"><skipped/></testcase></testsuite>')
    operations.ingest(tmp_path, d, manifest, report)
    assert data(d / 'evidence' / 'new.json')['counts'] == {'discovered': 2, 'passed': 1, 'failed': 0, 'skipped': 1}
    before = path.read_bytes()
    for content in ('', '<testsuite/>', '<bad'):
        report.write_text(content)
        manifest['evidence_id'] = 'bad'
        with pytest.raises(ValueError):
            operations.ingest(tmp_path, d, manifest, report)
        assert path.read_bytes() == before


def test_ingest_accepts_symlinked_project_root(tmp_path):
    d = setup_delivery(tmp_path)
    update(d / 'state.json', evidence=[])
    alias = tmp_path.parent / (tmp_path.name + '-alias')
    alias.symlink_to(tmp_path, target_is_directory=True)
    try:
        manifest = data(d / 'evidence' / 'run.json')
        manifest['evidence_id'] = 'symlinked-root'
        operations.ingest(alias, d, manifest)
        assert data(d / 'state.json')['evidence'] == ['symlinked-root']
    finally:
        alias.unlink()


@pytest.mark.parametrize('change, message', [('dirty', 'dirty'), ('candidate', 'candidate'), ('lock', 'lock'), ('evidence', 'digest')])
def test_resume_fails_closed(tmp_path, change, message):
    d = setup_delivery(tmp_path)
    path = d / 'state.json'
    record = state.transition(data(path), 'paused', 'resume', 'interrupted')
    state.write(path, record)
    if change == 'dirty':
        (tmp_path / 'acceptance' / 'test.py').write_text('changed')
    elif change == 'candidate':
        record = data(path)
        record['git']['candidate_commit'] = 'bad'
        put(path, record)
    elif change == 'lock':
        update(d / 'trusted-lock.json', digest='bad')
    else:
        (d / 'evidence' / 'report.xml').write_text('changed')
    before = path.read_bytes()
    with pytest.raises(ValueError, match=message):
        operations.resume(tmp_path, d)
    assert path.read_bytes() == before

@pytest.mark.parametrize('status', ['implementing', 'paused', 'blocked', 'verified', 'delivered'])
def test_run_start_rejects_unqualified_status(tmp_path, status):
    d = setup_delivery(tmp_path)
    changes = {'status': status}
    if status in ('paused', 'blocked'):
        changes.update(previous_status='implementing', blocker='interrupted')
    update(d / 'state.json', **changes)
    with pytest.raises(ValueError):
        operations.account(d, 'run-start', 'second')


def test_default_state_write_rejects_terminal_and_status_is_unvalidated(tmp_path):
    d = setup_delivery(tmp_path)
    path = d / 'state.json'
    record = data(path)
    for status in ('verified', 'delivered'):
        record['status'] = status
        with pytest.raises(state.StateError):
            state.write(path, record)
    put(path, record)
    result = subprocess.run([sys.executable, '-m', 'delivery.fallback', 'status', 'example', '--root', str(tmp_path)], cwd=ROOT, capture_output=True, text=True, check=True)
    assert 'not validated' in json.loads(result.stdout)['validation']
