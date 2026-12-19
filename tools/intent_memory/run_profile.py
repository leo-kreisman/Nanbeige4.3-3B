"""Validate the pinned GGUF and launch the documented local server profile."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', required=True, type=Path)
    parser.add_argument('--model', required=True, type=Path)
    parser.add_argument('--port', type=int, default=18080)
    parser.add_argument('--cuda-device', help='Optional CUDA_VISIBLE_DEVICES; omit on macOS')
    parser.add_argument('--run', action='store_true', help='Execute after validation; otherwise print a JSON plan')
    args = parser.parse_args()
    lock = json.loads((ROOT / 'runtime-lock.json').read_text())
    server, model = args.server.resolve(), args.model.resolve()
    if not server.is_file() or not model.is_file():
        parser.error('Server and model must be existing files')
    digest = hashlib.sha256()
    with model.open('rb') as source:
        for block in iter(lambda: source.read(8 * 1024 * 1024), b''):
            digest.update(block)
    if model.stat().st_size != lock['model']['bytes'] or digest.hexdigest() != lock['model']['sha256']:
        parser.error('Model does not match the pinned Q4 artifact')
    help_result = subprocess.run([str(server), '--help'], capture_output=True, text=True, timeout=60)
    help_text = help_result.stdout + help_result.stderr
    for flag in ('--reasoning-budget', '--cache-ram', '--jinja'):
        if flag not in help_text:
            parser.error(f'Backend does not advertise required option {flag}')
    command = [str(server), '-m', str(model), '--host', '127.0.0.1', '--port', str(args.port)] + lock['server']['flags']
    print(json.dumps({'command': command, 'model_sha256': digest.hexdigest(),
                      'memory_limit': 'Not enforced by this launcher; use the documented measurement procedure'}, indent=2), flush=True)
    if args.run:
        env = os.environ.copy()
        if args.cuda_device is not None:
            env['CUDA_VISIBLE_DEVICES'] = args.cuda_device
        return subprocess.call(command, env=env)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
