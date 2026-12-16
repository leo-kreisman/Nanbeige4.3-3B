#!/usr/bin/env python3
"""Native GGUF build, provenance, conversion and launch helpers."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'vendor' / 'llama.cpp'

def run(args):
    subprocess.run([str(x) for x in args], check=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest='action', required=True)
    b = s.add_parser('build')
    b.add_argument('--backend', choices=['metal', 'cuda', 'cpu'], required=True)
    b.add_argument('--revision', default='master')
    d = s.add_parser('download')
    d.add_argument('--quant', choices=['Q4_K_M', 'Q6_K', 'Q8_0', 'BF16'], default='Q4_K_M')
    d.add_argument('--revision', default='main')
    for action in ['serve', 'bench']:
        a = s.add_parser(action)
        a.add_argument('--quant', default='Q4_K_M', choices=['Q4_K_M', 'Q6_K', 'Q8_0'])
        a.add_argument('--context', type=int, default=16384)
        a.add_argument('--kv', choices=['q8_0', 'q5_1', 'f16'], default='q8_0')
    c = s.add_parser('convert')
    c.add_argument('--hf-directory', type=pathlib.Path, required=True)
    a = p.parse_args()
    (ROOT / 'results').mkdir(exist_ok=True)
    (ROOT / 'models').mkdir(exist_ok=True)
    if a.action == 'build':
        if not (SOURCE / '.git').exists():
            run(['git', 'clone', 'https://github.com/ggml-org/llama.cpp.git', SOURCE])
        run(['git', '-C', SOURCE, 'fetch', 'origin', a.revision])
        run(['git', '-C', SOURCE, 'checkout', '--detach', 'FETCH_HEAD'])
        revision = subprocess.check_output(['git', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True)
        (ROOT / 'results/runtime-revision.txt').write_text(revision)
        flags = ['-DGGML_CUDA=' + ('ON' if a.backend == 'cuda' else 'OFF'),
                 '-DGGML_METAL=' + ('ON' if a.backend == 'metal' else 'OFF')]
        run(['cmake', '-S', SOURCE, '-B', ROOT / 'build', '-DCMAKE_BUILD_TYPE=Release', *flags])
        run(['cmake', '--build', ROOT / 'build', '--config', 'Release', '-j', '4',
             '--target', 'llama-server', 'llama-bench', 'llama-cli', 'llama-quantize'])
    elif a.action == 'download':
        from huggingface_hub import HfApi, hf_hub_download
        repo = 'Nanbeige/Nanbeige4.3-3B-GGUF'
        info = HfApi().model_info(repo, revision=a.revision, files_metadata=True)
        name = f'Nanbeige4.3-3B-{a.quant}.gguf'
        file = pathlib.Path(hf_hub_download(repo, name, revision=info.sha, local_dir=ROOT / 'models'))
        digest = hashlib.sha256()
        with file.open('rb') as stream:
            for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
                digest.update(chunk)
        sibling = next(x for x in info.siblings if x.rfilename == name)
        expected = getattr(sibling.lfs, 'sha256', None) if sibling.lfs else None
        if expected and digest.hexdigest() != expected:
            raise RuntimeError('Publisher SHA256 mismatch')
        receipt = dict(repo=repo, revision=info.sha, filename=name, bytes=file.stat().st_size,
                       sha256=digest.hexdigest(), publisher_sha256=expected)
        (ROOT / 'results' / f'{a.quant}-receipt.json').write_text(json.dumps(receipt, indent=2))
    elif a.action == 'convert':
        # Preserve the original architecture and loop metadata through the upstream converter.
        run([sys.executable, SOURCE / 'convert_hf_to_gguf.py', a.hf_directory,
             '--outfile', ROOT / 'models/Nanbeige4.3-3B-converted-BF16.gguf', '--outtype', 'bf16'])
    else:
        model = ROOT / 'models' / f'Nanbeige4.3-3B-{a.quant}.gguf'
        if not model.is_file():
            p.error('Download the selected official model first')
        if a.action == 'serve':
            run([ROOT / 'build/bin/llama-server', '-m', model, '--host', '127.0.0.1',
                 '--port', '8080', '--jinja', '-ngl', '99', '-fa', 'on', '-np', '1',
                 '-c', str(a.context), '-ctk', a.kv, '-ctv', a.kv,
                 '-b', '512', '-ub', '128', '--temp', '1', '--top-p', '0.95', '--top-k', '20',
                 '--chat-template-kwargs', '{"enable_thinking":false,"preserve_thinking":true}'])
        else:
            run([ROOT / 'build/bin/llama-bench', '-m', model, '-ngl', '99', '-fa', '1',
                 '-ctk', a.kv, '-ctv', a.kv, '-p', '512,4096', '-n', '256', '-r', '5', '-o', 'json'])

if __name__ == '__main__':
    main()
