"""Locked budget accounting, reconciliation and local evidence ingestion."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from delivery import contract, gate, state
from delivery.fallback import delivery_dir


def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', value):
        raise state.StateError('invalid identifier')
    return value


def account(directory, action, key):
    path = directory / 'state.json'
    with state.locked(path):
        record = state.read(path)
        ident(key)
        if action == 'run-start':
            block = record.get('budget_block')
            if (record['status'] != 'paused' or not isinstance(block, dict) or
                set(block) != {'limit', 'key'} or block['limit'] != 'max_slices_per_run' or
                not isinstance(block['key'], str) or not block['key'] or
                record['run']['slices_completed'] != record['budgets']['max_slices_per_run'] or
                record.get('blocker') != f"max_slices_per_run exhausted for {block['key']} ({record['run']['slices_completed']}/{record['budgets']['max_slices_per_run']})" or
                not isinstance(record.get('slices'), list) or
                any(not isinstance(item, str) or not item for item in record['slices']) or
                len(set(record['slices'])) != len(record['slices'])):
                raise state.StateError('run-start requires an exhausted slice-budget pause')
            check(directory.parent.parent, directory, record)
            history = record.setdefault('run_history', [])
            if (not isinstance(history, list) or any(not isinstance(item, str) or not item for item in history) or
                len(history) != len(set(history)) or record['run']['id'] in history or key in history or key == record['run']['id']):
                raise state.StateError('run ID already used or invalid history')
            history.append(record['run']['id'])
            record['run'] = {'id': key, 'slices_completed': 0}
        else:
            if record['status'] in {'paused', 'blocked', 'verified', 'delivered'}:
                raise state.StateError('accounting requires an active delivery')
            if action == 'slice':
                slices = record.setdefault('slices', [])
                if not isinstance(slices, list) or key in slices:
                    raise state.StateError('invalid or duplicate slice completion')
                counts, counter, limit = record['run'], 'slices_completed', 'max_slices_per_run'
            else:
                category, limit = {'repair': ('repair_rounds', 'max_repair_rounds_per_slice'), 'retry': ('transient_retries', 'max_transient_retries_per_operation')}[action]
                counts, counter = record['attempts'][category], key
            count = counts.get(counter, 0)
            if count >= record['budgets'][limit]:
                reason = f'{limit} exhausted for {key} ({count}/{record["budgets"][limit]})'
                record = state.transition(record, 'paused', f'Review {limit} for {key} before continuing', reason)
                record['budget_block'] = {'limit': limit, 'key': key}
            else:
                counts[counter] = count + 1
                if action == 'slice':
                    slices.append(key)
        state.write(path, record)
        return record


def check(root, directory, record):
    index = contract.validate(gate.load(directory / 'acceptance.json'))
    if index['deliverable_id'] != directory.name or record.get('delivery_id') != directory.name:
        raise gate.GateError('delivery ID mismatch')
    head = gate.identity(root, record)
    gate.locked_inputs(root, directory, index, record)
    ids = record.get('evidence')
    if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids) or len(ids) != len(set(ids)):
        raise gate.GateError('invalid evidence IDs')
    if ids:
        gate.evidence(root, directory, index, record, head, require_complete=False)
    gate.side_effects(record)
    gate.identity(root, record)
    gate.locked_inputs(root, directory, index, record)
    return index, head


def resume(root, directory):
    path = directory / 'state.json'
    with state.locked(path):
        record = state.read(path)
        if record['status'] not in ('paused', 'blocked'):
            raise state.StateError('resume requires paused or blocked state')
        check(root, directory, record)
        block = record.get('budget_block')
        if block:
            limit, key = block['limit'], block['key']
            if limit == 'max_slices_per_run':
                count = record['run']['slices_completed']
            elif limit == 'max_repair_rounds_per_slice':
                count = record['attempts']['repair_rounds'].get(key, 0)
            elif limit == 'max_transient_retries_per_operation':
                count = record['attempts']['transient_retries'].get(key, 0)
            else:
                raise state.StateError('invalid budget blocker')
            if count >= record['budgets'][limit]:
                raise state.StateError(f'{limit} remains exhausted for {key}; explicitly resolve budget before resume')
        record['budget_block'] = None
        record.update(status=record['previous_status'], previous_status=None, blocker=None,
                      next_action=record.get('resume_next_action') or record['next_action'], resume_next_action=None)
        state.write(path, record)
        return record


def ingest(root, directory, manifest, report=None):
    root = Path(root).resolve(strict=True)
    directory = Path(directory).resolve(strict=True)
    path = directory / 'state.json'
    with state.locked(path):
        record = state.read(path)
        index, head = check(root, directory, record)
        if not isinstance(manifest, dict):
            raise gate.GateError('manifest must be an object')
        ident(manifest.get('evidence_id'))
        name = manifest['evidence_id']
        evidence_dir = contract._path(root, f'.delivery/{directory.name}/evidence')
        if not evidence_dir.is_dir():
            raise gate.GateError('evidence directory missing')
        target = evidence_dir / (name + '.json')
        if name in record.get('evidence', []) or target.exists() or target.is_symlink():
            raise gate.GateError('duplicate evidence ID')
        created = []
        try:
            manifest = dict(manifest)
            if report is not None:
                source = Path(report)
                results = gate.junit(source)
                destination = evidence_dir / (name + '.xml')
                if destination.exists() or destination.is_symlink():
                    raise gate.GateError('report destination exists')
                # Copy exactly the supplied report; validate the retained bytes again below.
                with source.open('rb') as src, destination.open('xb') as dst:
                    shutil.copyfileobj(src, dst)
                created.append(destination)
                rel = destination.relative_to(root).as_posix()
                counts = {k: list(results.values()).count(k) for k in ('passed', 'failed', 'skipped')}
                counts['discovered'] = len(results)
                manifest.update(kind='junit', report=rel, counts=counts,
                                artifacts=[{'path': rel, 'digest': contract.digest(destination.read_bytes())}])
            gate.atomic_json(target, manifest)
            created.append(target)
            trial = dict(record, evidence=record.get('evidence', []) + [name])
            gate.evidence(root, directory, index, trial, head, require_complete=False)
            gate.identity(root, record)
            gate.locked_inputs(root, directory, index, record)
            state.write(path, trial)
        except Exception:
            for item in reversed(created):
                item.unlink(missing_ok=True)
            raise
        return trial


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['run-start', 'slice', 'repair', 'retry', 'resume', 'ingest', 'ingest-junit'])
    parser.add_argument('id')
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--key')
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    directory = delivery_dir(root, args.id)
    if args.action == 'resume':
        result = resume(root, directory)
    elif args.action.startswith('ingest'):
        if not args.manifest or (args.action == 'ingest-junit' and not args.report) or (args.action == 'ingest' and args.report):
            raise ValueError('manifest and, for ingest-junit, report required')
        result = ingest(root, directory, json.loads(args.manifest.read_text()), args.report)
    else:
        result = account(directory, args.action, args.key)
    print(json.dumps({'status': result['status'], 'blocker': result.get('blocker'), 'next_action': result['next_action']}))
    if result['status'] in ('paused', 'blocked'):
        sys.exit(2)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        sys.exit(1)
