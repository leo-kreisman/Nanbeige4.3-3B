import os
import subprocess,tempfile,json,time,resource,pathlib
root=pathlib.Path(tempfile.mkdtemp(prefix='beads-market-'));bd=os.environ.get('BD_BIN','bd')
r={'version':'1.4.2','scope':'Real upstream CLI and embedded Dolt; no model inference','checks':[],'commands':[],'workspace':str(root)}
def run(*args):
 t=time.monotonic();p=subprocess.run([bd,*args],cwd=root,capture_output=True,text=True,timeout=90);r['commands'].append({'args':args,'seconds':time.monotonic()-t,'returncode':p.returncode});
 if p.returncode:raise RuntimeError(p.stderr[-2000:]+p.stdout[-1000:])
 return p.stdout
try:
 subprocess.run(['git','init','-q',str(root)],check=True)
 run('init','--prefix','audit','--skip-agents','--skip-hooks','--non-interactive')
 a=json.loads(run('create','Create schema','--json'));b=json.loads(run('create','Implement API','--json'))
 run('dep','add',b['id'],a['id'])
 before=json.loads(run('ready','--json'));assert a['id'] in [x['id'] for x in before] and b['id'] not in [x['id'] for x in before];r['checks'].append('dependency_blocks_future_task')
 run('update',a['id'],'--status','in_progress');run('close',a['id'],'--reason','Schema verified by controlled fixture')
 after=json.loads(run('ready','--json'));assert a['id'] not in [x['id'] for x in after] and b['id'] in [x['id'] for x in after];r['checks'].append('completion_removes_active_and_unlocks_next')
 closed=json.loads(run('show',a['id'],'--json'));assert 'closed' in str(closed) and 'Schema verified' in str(closed);r['checks'].append('completed_history_survives_process_restart')
 run('update',b['id'],'--description','Current requirement: service port 9553')
 current=run('show',b['id'],'--json');assert '9553' in current;r['checks'].append('current_requirement_update')
 hist=run('history',a['id'],'--events','--json');r['history_excerpt']=hist[:3000];r['checks'].append('history_command_succeeds')
 r['status']='passed'
except Exception as e:r['status']='failed';r['error']=str(e)
r['peak_child_rss_kib']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
pathlib.Path(os.environ.get('RESULT_PATH', 'beads-results.json')).write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k not in ['commands','history_excerpt']}))
