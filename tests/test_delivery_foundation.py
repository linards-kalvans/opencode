import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = {'acceptance-engineer': 'openai/gpt-6.1-terra',
          'delivery-engineer': 'opencode-go/deepseek-v4.1-flash',
          'functional-evaluator': 'openai/gpt-6.2-sol'}
SKILLS = ('delivery-contract', 'acceptance-testing', 'delivery-orchestration',
          'delivery-resume', 'project-initialization')


def front(path):
    match = re.match(r'^---\n(.*?)\n---\n', path.read_text(), re.S)
    assert match, path
    return match.group(1)


def test_primary_and_unchanged_models():
    cfg = json.loads((ROOT / 'opencode.json').read_text())
    assert cfg['default_agent'] == 'dev-lead'
    for agent, model in {'dev-quick': 'openai/gpt-6.1-terra', 'pm-arch': 'openai/gpt-6.1-terra',
                         'research-quick': 'openai/gpt-6.1-terra', 'research-lead': 'openai/gpt-6.2-sol',
                         'dev-lead': 'openai/gpt-6.1-terra'}.items():
        assert cfg['agent'][agent]['mode'] == 'primary'
        assert cfg['agent'][agent]['model'] == model
    lead = cfg['agent']['dev-lead']['permission']
    assert lead['task'] == {'*': 'deny', 'acceptance-engineer': 'allow', 'delivery-engineer': 'allow',
                            'functional-evaluator': 'allow', 'code-reviewer': 'allow',
                            'docs-writer': 'allow', 'recovery': 'allow'}
    assert lead['filesystem_*'] == lead['trello_*'] == 'deny'
    assert not (ROOT / 'agents' / 'dev-lead.md').exists()


def test_specialists_are_unique_nonrecursive_and_scoped():
    cfg = json.loads((ROOT / 'opencode.json').read_text())
    for name, model in MODELS.items():
        assert name not in cfg['agent']
        f = front(ROOT / 'agents' / f'{name}.md')
        assert re.search(r'^mode: subagent$', f, re.M)
        assert re.search(rf'^model: {re.escape(model)}$', f, re.M)
        assert re.search(r'  task:\n    "\*": deny', f)
        for key in ('filesystem_*', 'trello_*', 'gpd-*'):
            assert f'  "{key}": deny' in f
        assert '  edit:\n    "*": deny' in f and '  external_directory:\n    "*": deny' in f
        assert '    ".delivery/*/handoffs/**": allow' in f
        if name == 'delivery-engineer':
            assert '    "tests/acceptance/**": deny' in f
            assert '    ".delivery/**": deny' in f
        else:
            assert '    ".delivery/*/evidence/**": allow' in f


def test_native_commands_skills_and_templates():
    for name in ('deliver', 'resume', 'delivery-status', 'evaluate'):
        f = front(ROOT / 'command' / f'{name}.md')
        assert re.search(r'^agent: dev-lead$', f, re.M)
    for name in SKILLS:
        f = front(ROOT / 'skills' / name / 'SKILL.md')
        assert re.search(rf'^name: {name}$', f, re.M)
        assert re.search(r'^description: .+', f, re.M)
    root = ROOT / 'delivery' / 'templates'
    for name in ('contract.md', 'decisions.md', 'progress.md', 'acceptance.json', 'state.json', 'evidence.json', 'handoff.json', 'adapter.json'):
        assert (root / name).is_file()
    for path in root.glob('*.json'):
        assert isinstance(json.loads(path.read_text()), dict)
    assert json.loads((ROOT / 'delivery' / 'acceptance.schema.json').read_text())['$schema']


def test_templates_align_with_existing_validators():
    import sys
    sys.path.insert(0, str(ROOT))
    from delivery.contract import ContractError, validate
    from delivery.state import validate as validate_state
    import pytest
    root = ROOT / 'delivery' / 'templates'
    index = json.loads((root / 'acceptance.json').read_text())
    with pytest.raises(ContractError):
        validate(index)  # Pending approval must not become an authorized contract.
    index['approval_status'] = 'authorized'
    validate(index)
    validate_state(json.loads((root / 'state.json').read_text()))
    for agent in ('dev-lead', *MODELS):
        assert f'"{agent}"' in (ROOT / 'plugin/gpd-mcp-filter/index.ts').read_text()


def test_fallback_status_is_read_only_and_refuses_ambiguous_or_escaping_ids(tmp_path):
    import subprocess
    import sys
    target = tmp_path / '.delivery' / 'example'
    target.mkdir(parents=True)
    for name in ('state.json', 'acceptance.json'):
        (target / name).write_bytes((ROOT / 'delivery/templates' / name).read_bytes())
    before = {p.name: p.read_bytes() for p in target.iterdir()}
    script = ROOT / 'delivery/fallback.py'
    result = subprocess.run([sys.executable, str(script), 'status', '--root', str(tmp_path)], capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)['status'] == 'discovering'
    assert before == {p.name: p.read_bytes() for p in target.iterdir()}
    result = subprocess.run([sys.executable, str(script), 'status', '../other', '--root', str(tmp_path)], capture_output=True, text=True)
    assert result.returncode != 0
    (tmp_path / '.delivery' / 'second').mkdir()
    result = subprocess.run([sys.executable, str(script), 'status', '--root', str(tmp_path)], capture_output=True, text=True)
    assert result.returncode != 0
    result = subprocess.run([sys.executable, str(script), 'resume', 'example'], capture_output=True, text=True, check=True)
    assert 'Select dev-lead' in result.stdout and 'example' in result.stdout
