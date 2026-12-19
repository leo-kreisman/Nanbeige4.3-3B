"""Real-model sequential coding acceptance run with state rotation and memory guard.

The deterministic harness owns task registration and coverage acknowledgement.
This is not a claim that the model autonomously discovers every requirement.
Generated code is executed locally in a temporary workspace; use a trusted model.
"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from engine import Store, Controller, LlamaTokenizer, Refused

STAGES = [
    ('money', 'Implement cents(text): convert a decimal string to integer cents using Decimal and ROUND_HALF_UP.', "assert m.cents('1.235')==124; assert m.cents('0.10')==10"),
    ('negative', 'cents must reject negative amounts with ValueError.', "reject(lambda:m.cents('-0.01'))"),
    ('finite', 'cents must reject NaN, Infinity and invalid numeric input with ValueError.', "\nfor s in ['NaN','Infinity','bad']: reject(lambda:m.cents(s))"),
    ('subtotal', 'Implement subtotal(lines): sum quantity * unit_cents for dictionaries. Empty list is zero.', "assert m.subtotal([])==0; assert m.subtotal([{'quantity':3,'unit_cents':125}])==375"),
    ('validation', 'subtotal must reject booleans, non-integers and negative quantities/unit_cents with ValueError.', "\nfor v in [-1,True,1.5]:\n for k in ['quantity','unit_cents']:\n  row={'quantity':1,'unit_cents':2};row[k]=v;reject(lambda:m.subtotal([row]))"),
    ('discount', 'Implement discount(total, basis_points): integer half-up discounted total; 1000 means 10 percent. Require nonnegative integer total and integer basis_points from 0 through 10000, excluding bool.', "assert m.discount(105,1000)==95, f'Expected discounted total 95 for 105 cents at 1000 basis points (10 percent); actual {m.discount(105,1000)}'; assert m.discount(100,10000)==0; reject(lambda:m.discount(100,10001)); reject(lambda:m.discount(True,0))"),
    ('tax', 'Implement tax(total,basis_points): integer half-up tax amount, nonnegative integer inputs excluding bool. Tax basis_points may exceed 10000.', "assert m.tax(105,1000)==11; assert m.tax(100,20000)==200; reject(lambda:m.tax(-1,100))"),
    ('invoice', 'Implement invoice(lines,discount_bps=0,tax_bps=0,currency="USD"): only USD accepted for now. Return dict currency,subtotal,discounted,tax,total; tax applies after discount.', "r=m.invoice([{'quantity':1,'unit_cents':105}],1000,1000);assert r=={'currency':'USD','subtotal':105,'discounted':95,'tax':10,'total':105}"),
    ('currency', 'REQUIREMENT UPDATE: invoice defaults to EUR and accepts ONLY EUR. USD is obsolete and must raise ValueError. Preserve all other behavior.', "r=m.invoice([{'quantity':1,'unit_cents':105}],1000,1000);assert r=={'currency':'EUR','subtotal':105,'discounted':95,'tax':10,'total':105};reject(lambda:m.invoice([],currency='USD'))"),
    ('format', 'Implement format_money(value): nonnegative integer cents to a string with exactly two decimal places, excluding bool.', "assert m.format_money(1)=='0.01';assert m.format_money(12345)=='123.45';reject(lambda:m.format_money(True))"),
    ('merge', 'Implement merge_lines(lines): dictionaries with sku,quantity,unit_cents. Combine identical sku and unit_cents pairs in first-seen order, preserving separate prices. Do not mutate input.', "a=[{'sku':'A','quantity':1,'unit_cents':20},{'sku':'A','quantity':2,'unit_cents':20},{'sku':'A','quantity':1,'unit_cents':30}];import copy;b=copy.deepcopy(a);r=m.merge_lines(a);assert a==b;assert r==[{'sku':'A','quantity':3,'unit_cents':20},{'sku':'A','quantity':1,'unit_cents':30}]"),
    ('final', 'Harden without changing the API: subtotal rejects non-dictionaries and missing fields with ValueError. Preserve every earlier function, EUR-only invoice, formatting and merging.', "reject(lambda:m.subtotal([None]));reject(lambda:m.subtotal([{}]));assert m.invoice([])['currency']=='EUR';assert m.format_money(m.invoice([])['total'])=='0.00'"),
]


def extract_module(text):
    """Select the final syntactically valid Python block, including repair replies."""
    blocks=re.findall(r'```(?:python|py)?\s*\n(.*?)```',text,re.DOTALL)
    candidates=blocks if blocks else [text]
    for candidate in reversed(candidates):
        try:
            tree=ast.parse(candidate)
            if not any(isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) for node in tree.body):
                continue
            return candidate.strip()+'\n'
        except SyntaxError:
            continue
    # Preserve invalid output for the independent verifier and its feedback.
    return text


def apply_module_update(previous,candidate):
    """Apply named Python definitions without deleting omitted working functions.

    This fixture supports imports, function definitions and docstrings only.
    It is not a general-purpose source editor. Independent tests validate semantics.
    """
    old=ast.parse(previous);new=ast.parse(candidate)
    imports=[];functions={};order=[]
    for tree in (old,new):
        for node in tree.body:
            if isinstance(node,(ast.Import,ast.ImportFrom)):
                source=ast.unparse(node)
                if source not in imports:imports.append(source)
            elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
                if node.name not in functions:order.append(node.name)
                functions[node.name]=ast.unparse(node)
            elif isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
                continue
            else:
                raise ValueError('Unsupported top-level statement in fixture module update')
    return '\n\n'.join(imports+[functions[name] for name in order])+'\n'


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--upstream',default='http://127.0.0.1:18080');ap.add_argument('--server-pid',type=int,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args(); args.output.parent.mkdir(parents=True,exist_ok=True)
    stop=threading.Event();samples=[];violations=[];guard_errors=[]
    def monitor():
        while not stop.wait(.5):
            try:
                rss=0
                for pid in [args.server_pid,os.getpid()]:
                    for line in Path(f'/proc/{pid}/status').read_text().splitlines():
                        if line.startswith('VmRSS:'):rss+=int(line.split()[1])*1024
                out=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid,used_memory','--format=csv,noheader,nounits'],text=True,timeout=5)
                gpu=sum(int(line.split(',')[1].strip())*1024**2 for line in out.splitlines() if int(line.split(',')[0])==args.server_pid)
                sample={'rss_bytes':rss,'gpu_bytes':gpu,'combined_bytes':rss+gpu};samples.append(sample)
                if rss+gpu>8*1024**3:
                    violations.append(sample);os.kill(args.server_pid,15);return
            except Exception as e:guard_errors.append(str(e));return
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    report={'scope':'Real sequential code generation with external deterministic task registration, coverage acknowledgement and test execution. Not autonomous OMP orchestration. Linux RSS plus per-process NVIDIA allocation sampled every 0.5s; not a cgroup hard cap or Mac measurement. Verification child processes and OS page cache are excluded.','stages':[]}
    try:
        with tempfile.TemporaryDirectory(prefix='intent-sequential-') as directory:
            work=Path(directory);db=str(work/'state.db');store=Store(db);tok=LlamaTokenizer(args.upstream)
            store.set_goal('Build and maintain the invoice Python library',['Preserve completed functionality','Use only Python standard library'],['All cumulative acceptance tests pass'])
            history=[];code='';checks=[]
            for index,(key,spec,check) in enumerate(STAGES):
                if key=='currency':
                    store.set_goal('Build and maintain the invoice Python library',['Preserve completed functionality','Use only Python standard library','EUR is the only currency; USD is superseded'],['All cumulative acceptance tests pass'])
                    checks=checks[:7]  # Replace only the explicitly superseded USD expectation.
                store.create(key,spec,['cumulative-tests'],[STAGES[index-1][0]] if index else [])
                store.transition(key,1,'in_progress',next_action=spec)
                checks.append(check)
                test="import invoice as m\ndef reject(f):\n try:f()\n except ValueError:return\n raise AssertionError('Expected ValueError')\n"+'\n'.join(checks)+'\n'
                (work/'verify.py').write_text(test)
                controller=Controller(store,tok,16384,4096,6000)
                feedback='';attempts=[]
                for attempt in range(5):
                    current=spec+'\nCurrent module:\n'+code+'\nLast verification feedback:\n'+feedback
                    if attempt:
                        names=re.findall(r'in (\w+)\n',feedback)
                        failed=names[-1] if names else 'the function implicated by the failure'
                        current+='\nREPAIR ATTEMPT '+str(attempt)+': The previous candidate FAILED. Correct '+failed+'. Return only the changed function definitions. Do not repeat the failed implementation. Required exception contracts must match exactly. Verification feedback is authoritative evidence of failure.'
                    messages=[{'role':'system','content':'Implement the requested Python module. Return Python imports and complete changed function definitions only, or the complete module. The editor preserves omitted functions and replaces named definitions. Verify the code against the reported failure before returning it.'}]+history+[{'role':'user','content':current}]
                    request={'messages':messages,'max_tokens':4096,'temperature':0 if not attempt else 0.6,'seed':42+attempt,'cache_prompt':True,'chat_template_kwargs':{'enable_thinking':bool(attempt)}}
                    try:prepared,checkpoint=controller.prepare(request)
                    except Refused as e:
                        if 'coverage' not in str(e):raise
                        store.acknowledge();prepared,checkpoint=controller.prepare(request)
                    started=time.monotonic();response=tok.post('/v1/chat/completions',prepared,timeout=120);elapsed=time.monotonic()-started
                    raw=response['choices'][0]['message']
                    (args.output.parent/f'{key}-attempt-{attempt+1}-response.json').write_text(json.dumps(raw,indent=2))
                    candidate=extract_module(raw.get('content',''))
                    previous=code
                    try:
                        code=apply_module_update(previous,candidate)
                    except (SyntaxError,ValueError) as error:
                        feedback='Edit rejected; original module preserved: '+str(error)
                        attempts.append({'passed':False,'rolled':checkpoint['rolled'],'input_tokens':checkpoint['input_tokens'],'seconds':elapsed,'feedback':feedback})
                        continue
                    (work/'invoice.py').write_text(code)
                    proof=store.verify(key,'cumulative-tests',[sys.executable,'-B','verify.py'],directory,timeout=10)
                    evidence=json.loads(store.db.execute('SELECT body FROM blobs WHERE id=?',(proof['artifact'],)).fetchone()[0]);feedback=Path(evidence['log_path']).read_text()[-2500:]
                    attempts.append({'passed':proof['passed'],'rolled':checkpoint['rolled'],'input_tokens':checkpoint['input_tokens'],'usage':response.get('usage'),'seconds':elapsed,'feedback':feedback})
                    if proof['passed']:break
                passed=attempts[-1]['passed'];report['stages'].append({'task':key,'passed':passed,'attempts':attempts})
                print(json.dumps({'task':key,'passed':passed,'attempts':len(attempts),'tokens':attempts[-1]['input_tokens']}),flush=True)
                if not passed:break
                store.transition(key,2,'completed')
                # Oversized archived diagnostics ensure every later phase crosses a real token threshold.
                history += [{'role':'user','content':spec+'\n'+('Historical diagnostic record. '*2400)},{'role':'assistant','content':'Completed; evidence is stored externally.'}]
                store.db.close();store=Store(db)
            report['final_state']=store.state();report['history_events']=store.db.execute('SELECT count(*) FROM events').fetchone()[0]
            (args.output.parent/'sequential-final-invoice.py').write_text(code)
            store.db.close()
    except Exception as e:
        report['error']=str(e)
    finally:
        stop.set();thread.join(timeout=6)
        report.update({'memory_samples':len(samples),'peak_combined_bytes':max((x['combined_bytes'] for x in samples),default=0),'memory_violations':violations,'monitor_errors':guard_errors})
        report['passed']=len(report['stages'])==len(STAGES) and all(s['passed'] for s in report['stages']) and not report.get('error') and not violations and not guard_errors and bool(samples)
        args.output.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({'passed':report['passed'],'report':str(args.output)}),flush=True)
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
