"""Local fail-closed delivery checks. Run with python -m delivery.gate."""
import argparse
import json
from pathlib import Path
import subprocess
import os
import tempfile
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import math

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
    return result.stdout.rstrip('\n')


def identity(root, record):
    info = record.get('git', {})
    head = git(root, 'rev-parse', 'HEAD')
    if info.get('candidate_commit') != head or info.get('branch') != git(root, 'branch', '--show-current'):
        raise GateError('candidate or branch does not match HEAD')
    if git(root, 'status', '--porcelain', '--untracked-files=no', '--ignore-submodules=none'):
        raise GateError('tracked worktree is dirty')
    if git(root, 'status', '--porcelain', '--untracked-files=all', '--ignore-submodules=none'):
        raise GateError('worktree contains unignored untracked files or dirty submodules')
    for line in git(root, 'submodule', 'status', '--recursive').splitlines():
        if not line.startswith(' '):
            raise GateError('uninitialized or modified submodule cannot be verified')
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
    def metadata(node):
        forbidden = {'failure', 'error', 'skipped', 'testcase', 'testsuite', 'testsuites'}
        if any(item.tag in forbidden for item in node.iter() if item is not node):
            raise GateError('invalid nested JUnit structure')
    results = {}
    def visit(node):
        if node.tag not in ('testsuites', 'testsuite'):
            raise GateError('invalid JUnit suite structure')
        counts = dict(tests=0, failures=0, errors=0, skipped=0)
        for child in node:
            if child.tag in ('testsuite', 'testsuites'):
                if node.tag == 'testsuite' and child.tag == 'testsuites':
                    raise GateError('invalid nested JUnit structure')
                nested = visit(child)
                for key in counts:
                    counts[key] += nested[key]
            elif child.tag == 'testcase' and node.tag == 'testsuite':
                name = child.get('name')
                if not nonempty(name) or name in results:
                    raise GateError('missing or duplicate JUnit test ID')
                outcomes = [item.tag for item in child if item.tag in ('failure', 'error', 'skipped')]
                if len(outcomes) > 1 or any(item.tag not in ('failure', 'error', 'skipped', 'system-out', 'system-err', 'properties') for item in child):
                    raise GateError('invalid JUnit testcase structure')
                for item in child:
                    metadata(item)
                outcome = outcomes[0] if outcomes else None
                results[name] = 'skipped' if outcome == 'skipped' else 'failed' if outcome else 'passed'
                counts['tests'] += 1
                if outcome:
                    counts[{'failure': 'failures', 'error': 'errors', 'skipped': 'skipped'}[outcome]] += 1
            elif child.tag in ('error', 'failure', 'skipped', 'testcase'):
                raise GateError('invalid suite-level JUnit outcome or structure')
            elif child.tag not in ('properties', 'system-out', 'system-err'):
                raise GateError('invalid JUnit suite child')
            else:
                metadata(child)
        for key, actual in counts.items():
            declared = node.get(key)
            if declared is not None and (not declared.isascii() or not declared.isdigit() or int(declared) != actual):
                raise GateError(f'inconsistent JUnit {key} total')
        return counts
    visit(root)
    if not results:
        raise GateError('zero discovered tests')
    return results


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def timestamp(value):
    if not nonempty(value):
        raise GateError('timestamp required')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError('timezone required')
        return parsed
    except ValueError:
        raise GateError(f'invalid timestamp: {value}') from None


def artifacts(root, directory, entries):
    if not isinstance(entries, list) or not entries:
        raise GateError('artifact paths and hashes required')
    result = {}
    for item in entries:
        if not isinstance(item, dict) or set(item) != {'path', 'digest'}:
            raise GateError('malformed artifact')
        path = contract._path(root, item['path'])
        try:
            path.relative_to(directory / 'evidence')
        except ValueError:
            raise GateError('artifact must be in delivery evidence directory') from None
        if path in result or not path.is_file() or path.stat().st_size == 0:
            raise GateError(f'missing, empty or duplicate artifact: {path}')
        if contract.digest(path.read_bytes()) != item['digest']:
            raise GateError(f'artifact digest mismatch: {path}')
        result[path] = item['digest']
    return result


def evidence(root, directory, index, record, head, require_complete=True):
    ids = record.get('evidence')
    if not isinstance(ids, list) or not ids or any(not isinstance(i, str) for i in ids) or len(ids) != len(set(ids)):
        raise GateError('evidence IDs required and unique')
    mapped, manual = {}, {}
    evaluation = review = False
    for ident in ids:
        if not ident or not all(c.isascii() and (c.isalnum() or c in '-_') for c in ident):
            raise GateError('invalid evidence ID')
        manifest = load(contract._path(root, f'.delivery/{directory.name}/evidence/{ident}.json'))
        if not isinstance(manifest, dict) or type(manifest.get('schema_version')) is not int or manifest['schema_version'] != 1 or manifest.get('evidence_id') != ident:
            raise GateError(f'{ident}: invalid evidence schema or ID')
        if (manifest.get('candidate_commit') != head or manifest.get('branch') != record['git']['branch'] or
            type(manifest.get('contract_revision')) is not int or manifest.get('contract_revision') != index['contract_revision'] or
            manifest.get('contract_digest') != contract.digest(contract.canonical(index))):
            raise GateError(f'{ident}: stale candidate, branch or contract evidence')
        evaluator = manifest.get('evaluator')
        if not isinstance(evaluator, dict) or not all(nonempty(evaluator.get(k)) for k in ('identity', 'role')) or any(k in evaluator and not nonempty(evaluator[k]) for k in ('model', 'session')):
            raise GateError(f'{ident}: evaluator identity and role required')
        for field in ('command', 'working_directory', 'environment', 'suite'):
            if not nonempty(manifest.get(field)):
                raise GateError(f'{ident}: {field} required')
        start, finish = timestamp(manifest.get('started_at')), timestamp(manifest.get('finished_at'))
        duration = manifest.get('duration_seconds')
        if type(duration) not in (int, float) or not math.isfinite(duration) or duration < 0 or finish < start or abs((finish-start).total_seconds() - duration) > 1:
            raise GateError(f'{ident}: inconsistent duration')
        if type(manifest.get('exit_code')) is not int or manifest['exit_code'] != 0:
            raise GateError(f'{ident}: runner failed or exit code missing')
        findings = manifest.get('findings')
        if not isinstance(findings, list) or any(not isinstance(f, dict) or f.get('severity') not in ('blocking', 'non-blocking') or not nonempty(f.get('description')) for f in findings):
            raise GateError(f'{ident}: malformed findings')
        if any(f['severity'] == 'blocking' for f in findings):
            raise GateError(f'{ident}: unresolved blocking finding')
        files = artifacts(root, directory, manifest.get('artifacts'))
        kind = manifest.get('kind')
        if kind == 'junit':
            if not nonempty(manifest.get('check_kind')):
                raise GateError(f'{ident}: check_kind required')
            report = contract._path(root, manifest.get('report'))
            if report not in files:
                raise GateError(f'{ident}: report must be a hashed artifact')
            results = junit(report)
            if require_complete and any(result != 'passed' for result in results.values()):
                raise GateError(f'{ident}: JUnit report contains failed or skipped tests')
            counts = {k: list(results.values()).count(k) for k in ('passed', 'failed', 'skipped')}
            counts['discovered'] = len(results)
            declared = manifest.get('counts')
            if not isinstance(declared, dict) or set(declared) != set(counts) or any(type(declared[k]) is not int or declared[k] != v for k, v in counts.items()):
                raise GateError(f'{ident}: declared JUnit counts differ from report')
            for name, result in results.items():
                key = (manifest['suite'], name)
                if key in mapped:
                    raise GateError(f'duplicate check evidence: {key}')
                mapped[key] = (result, manifest['check_kind'])
        elif kind in ('functional-evaluation', 'review'):
            if manifest.get('result') != 'passed' or manifest.get('independent') is not True:
                raise GateError(f'{ident}: independent passing {kind} required')
            if kind == 'functional-evaluation':
                if evaluator['role'] != 'functional-evaluator':
                    raise GateError(f'{ident}: functional-evaluator role required')
                evaluation = True
            else:
                if evaluator['role'] != 'code-reviewer':
                    raise GateError(f'{ident}: code-reviewer role required')
                review = True
        elif kind == 'manual':
            criterion = manifest.get('criterion')
            if not nonempty(criterion) or criterion in manual or not nonempty(manifest.get('reviewer')) or manifest.get('reviewer') != evaluator['identity'] or manifest.get('observed_result') != 'passed':
                raise GateError(f'{ident}: incomplete or duplicate manual evidence')
            timestamp(manifest.get('observed_at'))
            manual[criterion] = True
        else:
            raise GateError(f'{ident}: unknown evidence kind')
    if not require_complete:
        return
    errors = []
    for criterion in index['criteria']:
        if not criterion['required']:
            continue
        if criterion['interface'] == 'manual':
            if criterion['id'] not in manual:
                errors.append(f"{criterion['id']}: manual evidence missing")
        else:
            for check in criterion['checks']:
                key = (check['suite'], check['test_id'])
                if mapped.get(key, ('not_run', None))[0] != 'passed':
                    errors.append(f"{criterion['id']}: {key} is {mapped.get(key, ('not_run',))[0]}")
    for check in index.get('required_checks', []):
        key = (check['suite'], check['test_id'])
        if mapped.get(key) != ('passed', check['kind']):
            errors.append(f"required check {key} ({check['kind']}) missing or not passed")
    if not evaluation:
        errors.append('independent functional evaluation missing')
    if index.get('code_review_required', True) and not review:
        errors.append('independent code review missing')
    if errors:
        raise GateError('; '.join(errors))


def side_effects(record):
    effects = record.get('side_effects', {})
    if not isinstance(effects, dict):
        raise GateError('invalid side effects')
    for key, value in effects.items():
        if not nonempty(key) or not isinstance(value, dict) or value.get('status') not in ('pending', 'complete'):
            raise GateError(f'invalid side effect: {key}')
        if value['status'] == 'pending':
            raise GateError(f'side effect {key} is pending; reconcile manually before retrying')
    return effects


def validate_candidate(root, directory, record):
    index = contract.validate(load(directory / 'acceptance.json'))
    if index['deliverable_id'] != directory.name or record.get('delivery_id') != directory.name:
        raise GateError('delivery ID mismatch')
    side_effects(record)
    head = identity(root, record)
    locked_inputs(root, directory, index, record)
    evidence(root, directory, index, record, head)
    identity(root, record)
    if contract.validate(load(directory / 'acceptance.json')) != index:
        raise GateError('acceptance contract changed during validation')
    locked_inputs(root, directory, index, record)
    evidence(root, directory, index, record, head)
    side_effects(record)
    return head, index


def gate(root, directory):
    path = directory / 'state.json'
    with state.locked(path):
        record = state.read(path)
        if record['status'] != 'final_review' or record.get('blocker') or any(record.get(k) is not None for k in ('verified_candidate_commit', 'verified_contract_digest', 'verified_at', 'integration', 'delivered_at')):
            raise GateError('gate requires an unverified final_review state')
        head, index = validate_candidate(root, directory, record)
        record.update(status='verified', verified_candidate_commit=head,
                      verified_contract_digest=contract.digest(contract.canonical(index)),
                      verified_at=datetime.now(timezone.utc).isoformat(), next_action='Record integration when complete')
        state.write(path, record, allow_terminal=True)


def mark_delivered(root, directory, identifier, artifact, digest):
    path = directory / 'state.json'
    with state.locked(path):
        record = state.read(path)
        if record['status'] != 'verified' or not nonempty(identifier) or not nonempty(artifact) or not nonempty(digest):
            raise GateError('delivery requires verified state, integration identifier and hashed evidence')
        timestamp(record.get('verified_at'))
        head, index = validate_candidate(root, directory, record)
        if record.get('verified_candidate_commit') != head or record.get('verified_contract_digest') != contract.digest(contract.canonical(index)):
            raise GateError('verified candidate or contract mismatch')
        artifacts(root, directory, [{'path': artifact, 'digest': digest}])
        integration = load(contract._path(root, artifact))
        if (not isinstance(integration, dict) or integration.get('identifier') != identifier or
            integration.get('candidate_commit') != head or integration.get('type') not in ('branch', 'commit', 'pr', 'integration') or
            not nonempty(integration.get('result'))):
            raise GateError('integration evidence must bind identifier, type, result and candidate')
        record.update(status='delivered', integration={'identifier': identifier, 'artifact': artifact, 'digest': digest},
                      delivered_at=datetime.now(timezone.utc).isoformat(), next_action='Delivery recorded')
        validate_candidate(root, directory, record)
        artifacts(root, directory, [{'path': artifact, 'digest': digest}])
        state.write(path, record, allow_terminal=True)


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
    parser.add_argument('action', choices=['gate', 'freeze', 'mark-delivered'])
    parser.add_argument('id')
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--role')
    parser.add_argument('--path', action='append', default=[])
    parser.add_argument('--reason')
    parser.add_argument('--integration')
    parser.add_argument('--artifact')
    parser.add_argument('--digest')
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    directory = delivery_dir(root, args.id)
    if args.action == 'gate':
        gate(root, directory)
        print('verified')
    elif args.action == 'mark-delivered':
        mark_delivered(root, directory, args.integration, args.artifact, args.digest)
        print('delivered')
    else:
        freeze_lock(root, directory, args.role, args.path, args.reason)
        print('lock recorded')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        sys.exit(1)
