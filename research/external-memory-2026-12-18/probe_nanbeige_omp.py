import sys,os,tempfile,subprocess,json,time,urllib.request
from pathlib import Path
REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/'tools/intent_memory'))
from engine import Store
with tempfile.TemporaryDirectory() as d:
 root=REPO/'tools/intent_memory';db=str(Path(d)/'s.db');s=Store(db);s.set_goal('Report the current project state',['Currency EUR'],['Correct report']);s.db.close()
 g=subprocess.Popen([sys.executable,str(root/'main.py'),'--db',db,'serve','--upstream','http://127.0.0.1:18080','--port','18098'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  time.sleep(1)
  provider=Path(d)/'provider.ts';provider.write_text('export default function(pi){pi.registerProvider("intent-live",{baseUrl:"http://127.0.0.1:18098/v1",apiKey:"local",api:"openai-completions",models:[{id:"local",name:"Nanbeige",reasoning:false,input:["text"],cost:{input:0,output:0,cacheRead:0,cacheWrite:0},contextWindow:16384,maxTokens:512}]});}')
  env=os.environ.copy();env.update({'PI_CODING_AGENT_DIR':d+'/agent','PI_CONFIG_DIR':d+'/config','INTENT_MEMORY_URL':'http://127.0.0.1:18098','INTENT_ACTIVE_TOOLS':'intent_state,intent_read','NO_COLOR':'1'})
  cmd=['omp','--system-prompt','You are a concise worker. Call intent_state with action state, then report the currency. Do not create tasks for this read-only request.','--no-session','--no-tools','--no-lsp','--no-title','--no-skills','--no-rules','--no-extensions','-e',str(provider),'-e',str(root/'omp-extension.ts'),'--model','intent-live/local','--max-time','45s','-p','Call the state tool and report the currency.']
  r=subprocess.run(cmd,cwd=d,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=55)
  s=Store(db);events=[dict(x) for x in s.db.execute('select kind,body from events')];s.db.close()
  result={'scope':'Actual OMP + real Nanbeige Q4 + gateway; one read-only tool task, not an autonomous coding benchmark','exit_code':r.returncode,'stdout':r.stdout[-6000:],'stderr':r.stderr[-2000:],'events':events}
  (Path(__file__).parent/'nanbeige-live-omp.json').write_text(json.dumps(result,indent=2))
  print(json.dumps({'exit_code':r.returncode,'stdout':r.stdout[-1500:],'event_kinds':[e['kind'] for e in events]}))
 finally:g.terminate();g.wait()
