"""Optional real OMP binary smoke test with a fake local model; no credentials."""
import json, os, shutil, subprocess, sys, unittest
from pathlib import Path
import test_transport as transport
from test_transport import Upstream, ROOT
from engine import Store

@unittest.skipUnless(shutil.which('omp'),'OMP binary not installed')
class LiveOMP(unittest.TestCase):
    setUp=transport.TransportTests.setUp
    tearDown=transport.TransportTests.tearDown
    def test_real_host_loads_adapter_and_calls_gateway(self):
        s=Store(self.db);s.transition('a',1,'in_progress',next_action='Verify fixture');s.verify('a','test',[sys.executable,'-c','pass'],self.tmp.name);s.transition('a',2,'completed');s.db.close()
        Upstream.tool_once=True
        provider=Path(self.tmp.name)/'provider.ts'
        provider.write_text('export default function(pi){pi.registerProvider("intent-fixture",{baseUrl:'+json.dumps(self.base+'/v1')+',apiKey:"local-test-only",api:"openai-completions",models:[{id:"fake",name:"Fake local fixture",reasoning:false,input:["text"],cost:{input:0,output:0,cacheRead:0,cacheWrite:0},contextWindow:16384,maxTokens:4096}]});}')
        env=os.environ.copy();env.update({'PI_CODING_AGENT_DIR':str(Path(self.tmp.name)/'agent'),'PI_CONFIG_DIR':str(Path(self.tmp.name)/'config'),'INTENT_MEMORY_URL':self.base,'INTENT_ACTIVE_TOOLS':'intent_state,intent_read','NO_COLOR':'1'})
        overlay=Path(self.tmp.name)/'overlay.yml';overlay.write_text('mcp:\n  allowedServers: [intent-no-external-servers]\n')
        cmd=['omp','--config',str(overlay),'--system-prompt','You are a local coding worker. Use authoritative intent state. Preserve constraints, verify completion, and checkpoint before rollover.','--no-session','--no-tools','--no-lsp','--no-title','--no-skills','--no-rules','--no-extensions','-e',str(provider),'-e',str(ROOT/'omp-extension.ts'),'--model','intent-fixture/fake','--max-time','15s','-p','Reply ok.']
        try:
            p=subprocess.run(cmd,cwd=self.tmp.name,env=env,text=True,capture_output=True,stdin=subprocess.DEVNULL,timeout=20)
        except subprocess.TimeoutExpired as e:
            p=subprocess.CompletedProcess(cmd,124,(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else (e.stdout or ''),(e.stderr or b'').decode() if isinstance(e.stderr,bytes) else (e.stderr or ''))
        result={'exit_code':p.returncode,'stdout':p.stdout[-3000:],'stderr':p.stderr[-3000:],'inference_calls':len([1 for path,b in Upstream.calls if path=='/v1/chat/completions']),'template_request_sizes':[len(json.dumps(b)) for path,b in Upstream.calls if path=='/apply-template'],'template_parts':[{'keys':list(b),'messages':[(m.get('role'),len(json.dumps(m.get('content','')))) for m in b.get('messages',[])],'tools':[t.get('function',{}).get('name') for t in b.get('tools',[])]} for path,b in Upstream.calls if path=='/apply-template'][:1]}
        if os.environ.get('INTENT_TEST_RESULT'):
            Path(os.environ['INTENT_TEST_RESULT']).write_text(json.dumps(result,indent=2))
        self.assertEqual(p.returncode,0,json.dumps(result))
        self.assertEqual(result['inference_calls'],2,json.dumps(result))
        calls=[b for path,b in Upstream.calls if path=='/v1/chat/completions'];self.assertIn('[INTENT_MEMORY_STATE]',json.dumps(calls[0]))

if __name__=='__main__':unittest.main(verbosity=2)
