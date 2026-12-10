"""Read-only OpenCode smoke against a disposable copy of this configuration.

Run explicitly: python tests/runtime_delivery_smoke.py /path/to/opencode
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BIN = sys.argv[1] if len(sys.argv) > 1 else '/home/linards/.opencode/bin/opencode'
EXPECTED = {'dev-lead': ('primary', 'openai', 'gpt-6.1-terra'),
            'acceptance-engineer': ('subagent', 'openai', 'gpt-6.1-terra'),
            'delivery-engineer': ('subagent', 'opencode-go', 'deepseek-v4.1-flash'),
            'functional-evaluator': ('subagent', 'openai', 'gpt-6.2-sol'),
            'dev-quick': ('primary', 'openai', 'gpt-6.1-terra'),
            'pm-arch': ('primary', 'openai', 'gpt-6.1-terra'),
            'research-quick': ('primary', 'openai', 'gpt-6.1-terra'),
            'research-lead': ('primary', 'openai', 'gpt-6.2-sol'),
            'data-profiler': ('subagent', 'opencode-go', 'deepseek-v4.1-flash'),
            'stats-researcher': ('subagent', 'opencode-go', 'glm-5.2'),
            'feature-engineer': ('subagent', 'opencode-go', 'deepseek-v4.1-flash'),
            'model-trainer': ('subagent', 'opencode-go', 'kimi-k2.7-code'),
            'report-writer': ('subagent', 'opencode-go', 'qwen3.7-plus')}

with tempfile.TemporaryDirectory(prefix='oc-delivery-smoke-') as name:
    scratch = Path(name)
    config = scratch / 'config' / 'opencode'
    config.mkdir(parents=True)
    for item in ('opencode.json', 'agents', 'prompts', 'skills', 'command', 'plugin'):
        source = ROOT / item
        if source.is_dir():
            shutil.copytree(source, config / item, ignore=shutil.ignore_patterns('node_modules'))
        else:
            shutil.copy2(source, config / item)
    env = {k: v for k, v in os.environ.items() if not (k.startswith('OPENCODE_') or k.endswith('_API_KEY'))}
    env.update({'XDG_CONFIG_HOME': str(scratch / 'config'), 'XDG_DATA_HOME': str(scratch / 'data'),
                'XDG_STATE_HOME': str(scratch / 'state'), 'XDG_CACHE_HOME': str(scratch / 'cache'),
                'OPENCODE_CONFIG': str(config / 'opencode.json'), 'OPENCODE_CONFIG_DIR': str(config),
                'OPENCODE_DISABLE_MODELS_FETCH': '1', 'OPENCODE_DISABLE_AUTOUPDATE': '1'})
    def run(*args):
        completed = subprocess.run([BIN, *args], cwd=scratch, env=env, text=True, capture_output=True, timeout=30, check=True)
        return json.loads(completed.stdout)
    sources = run('debug', 'config', '--standalone')
    assert any(x.get('path') == str(config / 'opencode.json') and x.get('info', {}).get('default_agent') == 'dev-lead' for x in sources)
    agents = {x['id']: x for x in run('debug', 'agents', '--standalone')}
    for name, (mode, provider, model) in EXPECTED.items():
        agent = agents[name]
        assert (agent['mode'], agent['model']['providerID'], agent['model']['id']) == (mode, provider, model)
    for name in ('acceptance-engineer', 'delivery-engineer', 'functional-evaluator'):
        rules = [x for x in agents[name]['permissions'] if x['action'] == 'subagent']
        assert rules[-1]['resource'] == '*' and rules[-1]['effect'] == 'deny'
    print('PASS copied config source/default, 13 agents/models, specialist resolved task denials')
    print('NOTE config discovery also includes the existing ~/.opencode source; no service restart')
    for operation in ('skill.list', 'command.list'):
        result = run('api', '--standalone', operation)
        data = result.get('data', [])
        print(f'{operation}: {len(data)} entries; native discovery/binding requires further validation' if not data else f'{operation}: {len(data)} entries')
    print('NOT TESTED actual tool denial, command execution, skill loading, inference')
