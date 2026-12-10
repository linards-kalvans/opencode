"""Exercise real subprocesses and the local delivery helper in a disposable project."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

REPO = Path(__file__).resolve().parents[2]
DEMO = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
from delivery import contract, gate

BASELINE = '8944fa5'
PATHS = ['acceptance', 'fixtures', 'api/README.md', 'run_demo.py']

def classify(report, exit_code, expected):
    try:
        results = gate.junit(report)
    except gate.GateError:
        return 'blocked'
    if set(results) != set(expected) or any(v == 'skipped' for v in results.values()):
        return 'blocked'
    root = ET.parse(report).getroot()
    failures = [case.findtext('failure', '') + case.findtext('error', '') for case in root.iter('testcase') if case.find('failure') is not None or case.find('error') is not None]
    if any('BrowserType.launch' in failure or 'ModuleNotFoundError' in failure for failure in failures):
        return 'blocked'
    if exit_code == 0 and all(v == 'passed' for v in results.values()):
        return 'passed'
    if exit_code == 1 and any(v == 'failed' for v in results.values()):
        return 'failed'
    return 'blocked'

def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, text=True).stdout.strip()

def execute(root, suite, label, expected, browser_path=None):
    report = root / '.delivery' / 'delivery-demo' / 'evidence' / (label + '.xml')
    env = os.environ.copy()
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['DEMO_ARTIFACTS'] = str(report.parent / (label + '-artifacts'))
    if browser_path is not None:
        env['DEMO_BROWSER_PATH'] = browser_path
    command = [sys.executable, str(root / 'acceptance' / 'run_suite.py'), suite, '--report', str(report)]
    started = datetime.now(timezone.utc)
    before = time.monotonic()
    result = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True)
    duration = time.monotonic() - before
    finished = datetime.now(timezone.utc)
    status = classify(report, result.returncode, expected)
    print(f'{label}: {status}; exit={result.returncode}; {result.stdout.strip()}')
    return {'status': status, 'report': report, 'exit': result.returncode, 'command': command, 'start': started, 'finish': finished, 'duration': duration, 'stderr': result.stderr}

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--browser-path', default=os.environ.get('DEMO_BROWSER_PATH'))
    parser.add_argument('--output', type=Path, default=DEMO / '.artifacts' / 'demo')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='delivery-demo-') as tmp:
        root = Path(tmp)
        for name in ('acceptance', 'fixtures', 'api', 'browser'):
            shutil.copytree(DEMO / name, root / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        shutil.copy2(DEMO / 'run_demo.py', root / 'run_demo.py')
        (root / '.gitignore').write_text('.delivery/\n__pycache__/\n*.pyc\n')
        git(root, 'init', '-q')
        git(root, 'config', 'user.name', 'Synthetic Demo')
        git(root, 'config', 'user.email', 'demo@example.invalid')
        git(root, 'add', '.')
        git(root, 'commit', '-qm', 'Synthetic candidate')
        head = git(root, 'rev-parse', 'HEAD')
        branch = git(root, 'branch', '--show-current')
        directory = root / '.delivery' / 'delivery-demo'
        (directory / 'evidence').mkdir(parents=True)
        index = json.loads((root / 'acceptance/index.json').read_text())
        (directory / 'acceptance.json').write_text(json.dumps(index))
        record = json.loads((REPO / 'delivery/templates/state.json').read_text())
        record.update(delivery_id='delivery-demo', status='final_review', git={'base_commit': head, 'branch': branch, 'candidate_commit': head})
        (directory / 'state.json').write_text(json.dumps(record))
        gate.freeze_lock(root, directory, 'dev-lead', PATHS, None)
        lock = gate.load(directory / 'acceptance-lock.json')
        test_file = root / 'acceptance/browser_cases.py'
        original_test = test_file.read_bytes()
        try:
            test_file.write_bytes(original_test + b'\n# forbidden edit\n')
            try:
                gate.locked_inputs(root, directory, index, gate.load(directory / 'state.json'))
            except contract.ContractError:
                print('forbidden acceptance edit: rejected')
            else:
                raise RuntimeError('forbidden acceptance edit accepted')
        finally:
            test_file.write_bytes(original_test)
        gate.locked_inputs(root, directory, index, gate.load(directory / 'state.json'))
        expected = {suite: [c['checks'][0]['test_id'] for c in index['criteria'] if c['interface'] == suite] for suite in ('browser', 'api')}
        app = root / 'browser/app.py'
        candidate = app.read_bytes()
        baseline = subprocess.run(['git', '-C', str(REPO), 'show', BASELINE + ':examples/delivery-demo/browser/app.py'], check=True, capture_output=True).stdout
        try:
            app.write_bytes(baseline)
            for suite in ('browser', 'api'):
                result = execute(root, suite, 'baseline-' + suite, expected[suite], args.browser_path)
                require(result['status'] == 'failed', 'baseline must show behavioral failures, not blocked')
                observed = gate.junit(result['report'])
                failures = {name for name, value in observed.items() if value == 'failed'}
                expected_failures = {'test_reject_empty', 'test_reject_duplicate'} if suite == 'browser' else {'test_api_reject_invalid', 'test_api_reject_duplicate'}
                require(failures == expected_failures, f'unexpected baseline failures: {failures}')
                xml = ET.parse(result['report']).getroot()
                details = {case.get('name'): case.findtext('failure', '') for case in xml.iter('testcase')}
                for name in failures:
                    reason = ('Duplicate item' if 'duplicate' in name else 'Invalid item') if suite == 'browser' else 'AssertionError'
                    require(reason in details[name], f'{name}: failure did not demonstrate missing behavior')
        finally:
            app.write_bytes(candidate)
        results = {}
        for suite in ('browser', 'api'):
            results[suite] = execute(root, suite, 'candidate-' + suite, expected[suite], args.browser_path)
            require(results[suite]['status'] == 'passed', f'{suite} candidate did not pass')
        try:
            app.write_bytes(candidate.replace(b'            items.append(name)', b'            # deliberate missing persistence'))
            defect = execute(root, 'api', 'candidate-defect', expected['api'])
            require(defect['status'] == 'failed' and gate.junit(defect['report'])['test_api_create_list'] == 'failed', 'candidate defect not observed')
        finally:
            app.write_bytes(candidate)
        restored = execute(root, 'api', 'candidate-restored', expected['api'])
        require(restored['status'] == 'passed', 'restored candidate did not pass')
        unavailable = execute(root, 'browser', 'unavailable-browser', expected['browser'], '/nonexistent/delivery-demo-browser')
        require(unavailable['status'] == 'blocked', 'unavailable browser must be blocked')
        for report in (root / 'missing.xml', root / 'empty.xml'):
            if report.name == 'empty.xml':
                report.write_text('<testsuite/>')
            require(classify(report, 0, expected['api']) == 'blocked', 'missing/empty report accepted')
        print('missing and empty reports: blocked')
        record = gate.load(directory / 'state.json')
        for suite, result in results.items():
            report = result['report']
            counts_by_id = gate.junit(report)
            counts = {k: list(counts_by_id.values()).count(k) for k in ('passed', 'failed', 'skipped')}
            counts['discovered'] = len(counts_by_id)
            relative = report.relative_to(root).as_posix()
            manifest = {'schema_version': 1, 'evidence_id': suite, 'kind': 'junit', 'candidate_commit': head, 'branch': branch, 'contract_revision': index['contract_revision'], 'contract_digest': contract.digest(contract.canonical(index)), 'evaluator': {'identity': 'demo-runner', 'role': 'delivery-engineer'}, 'command': ' '.join(result['command']), 'working_directory': str(root), 'environment': sys.executable, 'suite': suite, 'started_at': result['start'].isoformat(), 'finished_at': result['finish'].isoformat(), 'duration_seconds': result['duration'], 'exit_code': result['exit'], 'findings': [], 'artifacts': [{'path': relative, 'digest': contract.digest(report.read_bytes())}], 'check_kind': 'acceptance', 'report': relative, 'counts': counts}
            (directory / 'evidence' / (suite + '.json')).write_text(json.dumps(manifest, indent=2))
            record['evidence'].append(suite)
        (directory / 'state.json').write_text(json.dumps(record))
        try:
            gate.gate(root, directory)
        except gate.GateError as exc:
            require('independent functional evaluation missing' in str(exc) and 'independent code review missing' in str(exc), f'unexpected gate failure: {exc}')
            print('final gate: blocked —', exc)
        else:
            raise RuntimeError('gate incorrectly passed without independent evidence')
        require(gate.load(directory / 'state.json')['status'] == 'final_review', 'gate changed state')
        # Preserve actual reports and metadata, not the synthetic Git repository.
        for item in (directory / 'evidence').iterdir():
            destination = args.output / item.name
            if item.is_dir():
                shutil.copytree(item, destination, dirs_exist_ok=True)
            else:
                shutil.copy2(item, destination)
        summary = {'baseline': 'behavioral failure', 'candidate': 'passed', 'forbidden_change': 'rejected', 'defect': 'failed', 'restored': 'passed', 'unavailable_capability': 'blocked', 'missing_empty_report': 'blocked', 'gate': 'blocked: independent evaluation and review missing'}
        (args.output / 'results.json').write_text(json.dumps(summary, indent=2) + '\n')
        print('results:', args.output / 'results.json')

if __name__ == '__main__':
    main()
