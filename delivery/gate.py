"""Local fail-closed delivery checks. Run with python -m delivery.gate."""
import argparse
import json
from pathlib import Path
import subprocess
import os
import tempfile
import sys
import xml.etree.ElementTree as ET

from delivery import contract, state
from delivery.fallback import delivery_dir


class GateError(ValueError):
    pass


def load(path):
    if path.is_symlink() or not path.is_file():
        raise GateError(f'missing or unsafe file: {path}')
    return json.loads(path.read_text())


def git(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True)
    if result.returncode:
        raise GateError(f'git {args[0]} failed: {result.stderr.strip()}')
    return result.stdout.strip()


def identity(root, record):
    info = record.get('git', {})
    head = git(root, 'rev-parse', 'HEAD')
    if info.get('candidate_commit') != head or info.get('branch') != git(root, 'branch', '--show-current'):
        raise GateError('candidate or branch does not match HEAD')
    if git(root, 'status', '--porcelain', '--untracked-files=no'):
        raise GateError('tracked worktree is dirty')
    base = info.get('base_commit')
    if not isinstance(base, str) or git(root, 'rev-parse', '--verify', base + '^{commit}') != base:
        raise GateError('base commit must be a full commit ID')
    return head


def locked_inputs(root, directory, index, record):
    lock = load(directory / 'acceptance-lock.json')
    trusted = load(directory / 'trusted-lock.json')
    if trusted.get('digest') != contract.digest(contract.canonical(lock)):
        raise GateError('trusted lock digest mismatch')
    if lock.get('git') != {'base_commit': record.get('git', {}).get('base_commit'),
                           'branch': record.get('git', {}).get('branch')}:
        raise GateError('lock Git identity mismatch')
    contract.verify(root, index, lock.get('snapshot'))
    if record.get('contract') != {'revision': index['contract_revision'],
                                  'digest': contract.digest(contract.canonical(index)),
                                  'approval': 'authorized'}:
        raise GateError('state contract mismatch')
    return lock


def junit(path):
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        raise GateError(f'invalid JUnit report: {exc}') from exc
    if root.tag not in {'testsuite', 'testsuites'}:
        raise GateError('invalid JUnit root')
    results = {}
    for case in root.iter('testcase'):
        name = case.get('name')
        if not name or name in results:
            raise GateError('missing or duplicate JUnit test ID')
        results[name] = ('failed' if any(case.find(tag) is not None for tag in ('failure', 'error'))
                         else 'skipped' if case.find('skipped') is not None else 'passed')
    if not results:
        raise GateError('zero discovered tests')
    return results


def evidence(root, directory, index, record, head):
    ids = record.get('evidence')
    if not isinstance(ids, list) or not ids or len(ids) != len(set(ids)):
        raise GateError('evidence IDs required and unique')
    mapped = {}
    independent = False
    review = False
    for ident in ids:
        if not isinstance(ident, str) or not ident or not all(c.isalnum() or c in '-_' for c in ident):
            raise GateError('invalid evidence ID')
        manifest = load(directory / 'evidence' / (ident + '.json'))
        if (manifest.get('candidate_commit') != head or
            manifest.get('contract_revision') != index['contract_revision'] or
            manifest.get('contract_digest') != contract.digest(contract.canonical(index))):
            raise GateError(f'{ident}: stale evidence')
        if manifest.get('findings') != []:
            raise GateError(f'{ident}: unresolved or malformed findings')
        if not isinstance(manifest.get('evaluator'), str) or not manifest['evaluator'].strip():
            raise GateError(f'{ident}: evaluator required')
        kind = manifest.get('kind')
        if kind == 'review':
            if manifest.get('result') != 'passed':
                raise GateError('review not passed')
            review = True
            continue
        if kind != 'junit' or manifest.get('independent') is not True:
            raise GateError(f'{ident}: independent machine evidence required')
        for field in ('suite', 'command', 'working_directory', 'started_at', 'finished_at', 'environment'):
            if not isinstance(manifest.get(field), str) or not manifest[field].strip():
                raise GateError(f'{ident}: {field} required')
        if type(manifest.get('exit_code')) is not int or manifest['exit_code'] != 0:
            raise GateError(f'{ident}: runner failed')
        report = contract._path(root, manifest.get('report'))
        try:
            report.relative_to(directory / 'evidence')
        except ValueError:
            raise GateError('report must be in delivery evidence directory') from None
        if contract.digest(report.read_bytes()) != manifest.get('report_digest'):
            raise GateError(f'{ident}: report digest mismatch')
        for name, result in junit(report).items():
            key = (manifest['suite'], name)
            if key in mapped:
                raise GateError(f'duplicate check evidence: {key}')
            mapped[key] = result
        independent = True
    for criterion in index['criteria']:
        if not criterion['required']:
            continue
        if criterion['interface'] == 'manual':
            raise GateError(f"{criterion['id']}: manual acceptance unsupported")
        for check in criterion['checks']:
            key = (check['suite'], check['test_id'])
            if mapped.get(key) != 'passed':
                raise GateError(f"{criterion['id']}: {key} is {mapped.get(key, 'not_run')}")
    if not independent or not review:
        raise GateError('independent evaluation and review required')


def gate(root, directory):
    path = directory / 'state.json'
    with state.locked(path):
        record = state.read(path)
        if record['status'] != 'final_review':
            raise GateError('gate requires final_review state')
        index = contract.validate(load(directory / 'acceptance.json'))
        if index['deliverable_id'] != directory.name or record.get('delivery_id') != directory.name:
            raise GateError('delivery ID mismatch')
        head = identity(root, record)
        locked_inputs(root, directory, index, record)
        evidence(root, directory, index, record, head)
        # Recheck mutable project inputs immediately before the atomic state update.
        identity(root, record)
        locked_inputs(root, directory, index, record)
        raise GateError('verification unavailable: review provenance, required checks and resume governance are not implemented')


def atomic_json(path, value):
    fd, temp = tempfile.mkstemp(prefix='.delivery-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(value, stream, sort_keys=True, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def freeze_lock(root, directory, role, paths, reason):
    if role not in {'dev-lead', 'acceptance-engineer'}:
        raise GateError('only the lead or acceptance engineer may create a lock')
    path = directory / 'state.json'
    with state.locked(path):
        record = state.read(path)
        index = contract.validate(load(directory / 'acceptance.json'))
        if index['deliverable_id'] != directory.name or record.get('delivery_id') != directory.name:
            raise GateError('delivery ID mismatch')
        old_path = directory / 'acceptance-lock.json'
        if old_path.exists():
            old = load(old_path)
            trusted = load(directory / 'trusted-lock.json')
            if trusted.get('digest') != contract.digest(contract.canonical(old)):
                raise GateError('existing trusted lock digest mismatch')
            if index['contract_revision'] <= old['snapshot']['contract_revision'] or not reason or not reason.strip():
                raise GateError('amendment requires higher approved revision and change reason')
        elif reason:
            raise GateError('change reason applies only to amendments')
        info = record.get('git', {})
        base = info.get('base_commit')
        branch = info.get('branch')
        if not isinstance(base, str) or git(root, 'rev-parse', '--verify', base + '^{commit}') != base or branch != git(root, 'branch', '--show-current'):
            raise GateError('valid base commit and current branch required')
        lock = {'snapshot': contract.freeze(root, index, paths),
                'git': {'base_commit': base, 'branch': branch},
                'change_reason': reason, 'owner': role}
        atomic_json(old_path, lock)
        atomic_json(directory / 'trusted-lock.json', {'digest': contract.digest(contract.canonical(lock))})
        record['contract'] = {'revision': index['contract_revision'],
                              'digest': contract.digest(contract.canonical(index)), 'approval': 'authorized'}
        if reason:
            record['evidence'] = []
            record['status'] = 'contract_ready'
            record['next_action'] = 'Re-establish baseline and evaluate the amended contract'
        state.write(path, record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['gate', 'freeze'])
    parser.add_argument('id')
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--role')
    parser.add_argument('--path', action='append', default=[])
    parser.add_argument('--reason')
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    directory = delivery_dir(root, args.id)
    if args.action == 'gate':
        gate(root, directory)
        print('verified')
    else:
        freeze_lock(root, directory, args.role, args.path, args.reason)
        print('lock recorded')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        sys.exit(1)
