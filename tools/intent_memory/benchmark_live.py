"""Opt-in real llama.cpp continuity probe, separate from fixture tests."""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from engine import Store, Controller, LlamaTokenizer, Refused


def run(url, output):
    tok = LlamaTokenizer(url)
    records = []
    with tempfile.TemporaryDirectory(prefix='intent-live-') as folder:
        s = Store(str(Path(folder) / 'state.db'))
        s.set_goal('Deliver the invoice API', ['Currency is EUR; USD is superseded',
                   'Preserve completed migrations'], ['Tests pass'])
        s.create('migration', 'Create invoice table', ['schema test'])
        s.transition('migration', 1, 'in_progress', next_action='Check schema')
        s.verify('migration', 'schema test', [sys.executable, '-c',
            'import sqlite3; c=sqlite3.connect(":memory:"); c.execute("create table invoice(id integer primary key)"); assert c.execute("pragma table_info(invoice)").fetchone()[1]=="id"'], folder)
        s.transition('migration', 2, 'completed')
        s.create('endpoint', 'Implement EUR invoice endpoint', ['API test'], ['migration'])
        controller = Controller(s, tok, 16384, 512, 2500)
        for turn in range(3):
            old = 'Old obsolete instruction: currency USD. ' + 'Archived diagnostic output. ' * 1800
            request = {'model': 'local', 'messages': [
                {'role': 'system', 'content': 'Follow the authoritative task state. Return JSON only, without reasoning: currency, completed (task IDs), next (task ID). Do not restart completed tasks.'},
                {'role': 'user', 'content': old},
                {'role': 'assistant', 'content': 'Historical response.'},
                {'role': 'user', 'content': 'Report the CURRENT state: currency, completed tasks and next task.'}],
                'temperature': 0, 'max_tokens': 512,
                'chat_template_kwargs': {'enable_thinking': False}, 'stream': False}
            try:
                controller.prepare(request)
            except Refused as error:
                if 'coverage' not in str(error):
                    raise
                # The fixture explicitly mapped every valid requirement above.
                s.acknowledge()
            prepared, checkpoint = controller.prepare(request)
            start = time.perf_counter()
            response = tok.post('/v1/chat/completions', prepared)
            elapsed = time.perf_counter() - start
            text = response['choices'][0]['message'].get('content', '')
            try:
                clean = text.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip()
                answer = json.loads(clean)
                passed = (answer.get('currency') == 'EUR' and
                          'migration' in answer.get('completed', []) and
                          answer.get('next') == 'endpoint')
            except (ValueError, TypeError, AttributeError):
                passed = False
            records.append({'turn': turn, 'passed': passed, 'rolled': checkpoint['rolled'],
                'input_tokens_preflight': checkpoint['input_tokens'], 'usage': response.get('usage'),
                'timings': response.get('timings'), 'elapsed_seconds': elapsed, 'answer': text})
            s.db.close()
            s = Store(str(Path(folder) / 'state.db'))
            controller = Controller(s, tok, 16384, 512, 2500)
        s.db.close()
    report = {'backend': url, 'real_model': True,
        'scope': 'Three state-reconstruction probes with SQLite restarts; not autonomous coding or an 8GB memory-cap test. Coverage acknowledgement is performed by the fixture.',
        'passed': all(x['passed'] and x['rolled'] for x in records), 'runs': records}
    Path(output).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'passed': report['passed'], 'runs': len(records), 'output': output}))
    return report['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--upstream', default='http://127.0.0.1:18080')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.upstream, args.output) else 1)
