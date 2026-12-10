"""Read-only status and natural-language fallback for native commands."""
import argparse
import json
from pathlib import Path
import re
import sys


def delivery_dir(root, ident):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', ident):
        raise ValueError('invalid delivery ID')
    directory = root / '.delivery'
    if directory.is_symlink():
        raise ValueError('.delivery must not be a symlink')
    base = directory.resolve(strict=True)
    if (base / ident).is_symlink():
        raise ValueError('delivery must not be a symlink')
    target = (base / ident).resolve(strict=True)
    if target.parent != base or not target.is_dir():
        raise ValueError('delivery path escapes .delivery')
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('deliver', 'resume', 'status', 'evaluate'))
    parser.add_argument('argument', nargs='?')
    parser.add_argument('--root', type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if args.action == 'status':
        base = root / '.delivery'
        if base.is_symlink():
            raise ValueError('.delivery must not be a symlink')
        if args.argument:
            ident = args.argument
        else:
            ids = sorted(p.name for p in base.iterdir() if p.is_dir() and not p.is_symlink())
            if len(ids) != 1:
                raise ValueError('supply a delivery ID when zero or multiple deliveries exist')
            ident = ids[0]
        path = delivery_dir(root, ident)
        if any((path / name).is_symlink() for name in ('state.json', 'acceptance.json')):
            raise ValueError('delivery records must not be symlinks')
        state = json.loads((path / 'state.json').read_text())
        acceptance = json.loads((path / 'acceptance.json').read_text())
        print(json.dumps({'delivery_id': ident, 'status': state.get('status'),
                          'validation': 'recorded status only; not validated',
                          'candidate': state.get('git', {}).get('candidate_commit'),
                          'base': state.get('git', {}).get('base_commit'), 'branch': state.get('git', {}).get('branch'),
                          'contract': state.get('contract'),
                          'lock': {'acceptance_lock_present': (path / 'acceptance-lock.json').is_file(), 'trusted_lock_present': (path / 'trusted-lock.json').is_file()},
                          'run': state.get('run'), 'budgets': state.get('budgets'), 'slices': state.get('slices'), 'side_effects': state.get('side_effects'),
                          'next_action': state.get('next_action'), 'blocker': state.get('blocker'),
                          'attempts': state.get('attempts'), 'criteria': acceptance.get('criteria'),
                          'evidence': state.get('evidence')}, indent=2))
        return
    if not args.argument:
        raise ValueError('request or delivery ID required')
    if args.action != 'deliver' and not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', args.argument):
        raise ValueError('invalid delivery ID')
    instruction = {'deliver': 'Discover and initialize or continue this delivery request',
                   'resume': 'Reconcile and resume this delivery ID without replaying side effects',
                   'evaluate': 'Independently evaluate the current candidate for this delivery ID'}[args.action]
    print('Select dev-lead and send this request:')
    print(f'{instruction}: {args.argument}')
    print('Read the relevant delivery skills from the active configuration. Use delivery.operations for reconciliation and budgets, and delivery.gate for verification.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f'error: {error}', file=sys.stderr)
        sys.exit(1)
