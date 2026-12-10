"""Run named acceptance cases and emit JUnit from real execution."""
import argparse
import importlib.util
import os
import sys
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

def run(suite, report):
    path = ROOT / 'acceptance' / (suite + '_cases.py')
    spec = importlib.util.spec_from_file_location('cases', path)
    cases = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cases)
    xml = ET.Element('testsuite', name=suite)
    failed = 0
    for name in sorted(n for n in dir(cases) if n.startswith('test_')):
        os.environ['DEMO_CASE'] = name
        start = time.monotonic()
        case = ET.SubElement(xml, 'testcase', name=name, classname=suite)
        try:
            getattr(cases, name)()
        except Exception:
            failed += 1
            ET.SubElement(case, 'failure', message='acceptance failure').text = traceback.format_exc()
        case.set('time', str(time.monotonic() - start))
    xml.set('tests', str(len(xml)))
    xml.set('failures', str(failed))
    report.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(xml).write(report, encoding='utf-8', xml_declaration=True)
    print(f'{suite}: {len(xml)-failed} passed, {failed} failed; {report}')
    return 1 if failed else 0

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('suite', choices=['browser', 'api'])
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    sys.exit(run(args.suite, args.report))
