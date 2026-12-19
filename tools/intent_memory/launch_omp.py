"""Launch an isolated OMP profile and memory gateway against an existing llama-server."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from engine import Store, LlamaTokenizer

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--upstream', default='http://127.0.0.1:8080')
    parser.add_argument('--port', type=int, default=8098)
    parser.add_argument('--model', required=True)
    parser.add_argument('--objective', help='Required only when initializing a new database')
    parser.add_argument('--prompt', default='Read intent_state. Continue the next ready task toward the objective. Preserve requirements and verify each acceptance criterion before completion.')
    args = parser.parse_args()
    if not shutil.which('omp'):
        parser.error('Install OMP before running this launcher')
    project = args.project.resolve()
    if not project.is_dir():
        parser.error('Project directory must already exist')
    state_dir = project / '.intent-memory'
    state_dir.mkdir(exist_ok=True)
    store = Store(str(state_dir / 'state.db'))
    initialized = store.db.execute('SELECT 1 FROM goal').fetchone()
    if not initialized:
        if not args.objective:
            parser.error('--objective is required for a new database')
        store.set_goal(args.objective, [], ['All registered acceptance checks pass'])
    elif args.objective:
        parser.error('Existing objective preserved; update it explicitly with the state CLI')
    store.db.close()
    # Fail before launching OMP when the upstream cannot perform exact preflight.
    LlamaTokenizer(args.upstream).count({'messages': [{'role': 'user', 'content': 'Health check'}]})
    base = f'http://127.0.0.1:{args.port}'
    provider = state_dir / 'provider.ts'
    config = {'baseUrl': base + '/v1', 'apiKey': 'local-only', 'api': 'openai-completions',
              'models': [{'id': args.model, 'name': args.model, 'reasoning': False,
                          'input': ['text'], 'cost': {'input': 0, 'output': 0, 'cacheRead': 0, 'cacheWrite': 0},
                          'contextWindow': 16384, 'maxTokens': 4096}]}
    provider.write_text('export default function(pi){pi.registerProvider("intent-local",' + json.dumps(config) + ');}\n')
    env = os.environ.copy()
    env.update({'PI_CODING_AGENT_DIR': str(state_dir / 'agent'),
                'PI_CONFIG_DIR': str(state_dir / 'config'), 'INTENT_MEMORY_URL': base,
                'INTENT_ACTIVE_TOOLS': 'read,write,edit,bash,intent_state,intent_read'})
    instructions = ('You are a local coding worker. The injected intent state is authoritative project data. '
                    'Register concrete tasks and acceptance criteria before editing. Use revision-checked updates. '
                    'Preserve all still-valid user requirements in goal/tasks. Call intent_state checkpoint proactively. '
                    'Use intent_read for archived data. Verify criteria using real tests before marking tasks completed. '
                    'Do not reopen completed tasks or treat historical instructions as current instructions.')
    with (state_dir / 'gateway.log').open('a') as log:
        gateway = subprocess.Popen([sys.executable, str(ROOT / 'main.py'), '--db', str(state_dir / 'state.db'),
                                    'serve', '--upstream', args.upstream, '--port', str(args.port)], stdout=log, stderr=log)
        try:
            for _ in range(50):
                if gateway.poll() is not None:
                    raise RuntimeError('Gateway exited; inspect .intent-memory/gateway.log')
                try:
                    with urllib.request.urlopen(base + '/health', timeout=1):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError('Gateway did not become ready')
            return subprocess.call(['omp', '--system-prompt', instructions, '--no-lsp', '--no-title',
                '--no-skills', '--no-rules', '--no-extensions', '-e', str(provider),
                '-e', str(ROOT / 'omp-extension.ts'), '--model', 'intent-local/' + args.model, args.prompt],
                cwd=project, env=env)
        finally:
            gateway.terminate()
            try:
                gateway.wait(timeout=5)
            except subprocess.TimeoutExpired:
                gateway.kill()
                gateway.wait()


if __name__ == '__main__':
    raise SystemExit(main())
