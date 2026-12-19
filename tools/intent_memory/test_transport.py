"""Real HTTP/MCP transports with a fake upstream, never a model benchmark."""
import json, socket, subprocess, sys, tempfile, threading, time, unittest, urllib.request, urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from engine import Store
ROOT=Path(__file__).resolve().parent

def port():
    with socket.socket() as s: s.bind(('127.0.0.1',0));return s.getsockname()[1]

class Upstream(BaseHTTPRequestHandler):
    calls=[]
    tool_once=False
    def log_message(self,*a): pass
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.calls.append((self.path,body))
        if self.path=='/apply-template': result={'prompt':json.dumps(body,sort_keys=True)}
        elif self.path=='/tokenize': result={'tokens':list(range(len(body['content'])//4+1))}
        elif self.path=='/v1/chat/completions':
            if body.get('stream'):
                if self.tool_once and len([1 for p,b in self.calls if p=='/v1/chat/completions'])==1:
                    chunk={'id':'fixture','object':'chat.completion.chunk','choices':[{'index':0,'delta':{'role':'assistant','tool_calls':[{'index':0,'id':'state-call','type':'function','function':{'name':'intent_state','arguments':'{"action":"state"}'}}]},'finish_reason':None}]}
                    final={'id':'fixture','object':'chat.completion.chunk','choices':[{'index':0,'delta':{},'finish_reason':'tool_calls'}]}
                    data=('data: '+json.dumps(chunk)+'\n\ndata: '+json.dumps(final)+'\n\ndata: [DONE]\n\n').encode()
                    self.send_response(200);self.send_header('Content-Type','text/event-stream');self.end_headers();self.wfile.write(data);return
                data=b'data: {"choices":[{"delta":{"content":"ok"}}]}\n\ndata: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n'
                self.send_response(200);self.send_header('Content-Type','text/event-stream');self.end_headers();self.wfile.write(data);return
            result={'choices':[{'message':{'role':'assistant','content':'ok'}}]}
        else: self.send_error(404);return
        data=json.dumps(result).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(data)

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/'state.db')
        s=Store(self.db);s.set_goal('Build service',['Keep interface'],['Tests pass']);s.create('a','Implement',['test']);s.db.close()
        Upstream.calls=[];Upstream.tool_once=False;self.up=HTTPServer(('127.0.0.1',0),Upstream);self.thread=threading.Thread(target=self.up.serve_forever,daemon=True);self.thread.start()
        self.gport=port();self.base='http://127.0.0.1:'+str(self.gport)
        self.proc=subprocess.Popen([sys.executable,str(ROOT/'main.py'),'--db',self.db,'serve','--upstream','http://127.0.0.1:'+str(self.up.server_port),'--port',str(self.gport)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        for _ in range(100):
            try:
                urllib.request.urlopen(self.base+'/health',timeout=.2).close();break
            except OSError: time.sleep(.03)
        else: self.fail('Gateway did not start')
    def tearDown(self):
        self.proc.terminate();self.proc.wait(timeout=5);self.proc.stderr.close();self.up.shutdown();self.up.server_close();self.tmp.cleanup()
    def post(self,path,body):
        req=urllib.request.Request(self.base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=10) as r:return r.read()
    def test_wire_roundtrip_and_rollover(self):
        payload={'messages':[{'role':'user','content':'old '*15000},{'role':'assistant','content':'old answer'},{'role':'user','content':'Continue'}]}
        with self.assertRaises(urllib.error.HTTPError): self.post('/v1/chat/completions',payload)
        self.post('/action',{'action':'checkpoint'})
        result=json.loads(self.post('/v1/chat/completions',payload))
        self.assertEqual(result['choices'][0]['message']['content'],'ok')
        calls=[b for p,b in Upstream.calls if p=='/v1/chat/completions'];self.assertEqual(len(calls),1)
        self.assertEqual(calls[0]['messages'][-1]['content'],'Continue');self.assertIn('[INTENT_MEMORY_STATE]',calls[0]['messages'][0]['content'])
        s=Store(self.db)
        try:self.assertEqual(s.db.execute("SELECT count(*) FROM events WHERE kind='after_model'").fetchone()[0],1)
        finally:s.db.close()
    def test_oversized_prefix_never_reaches_inference(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:self.post('/v1/chat/completions',{'messages':[{'role':'system','content':'x'*80000},{'role':'user','content':'go'}]})
        self.assertEqual(caught.exception.code,409)
        self.assertEqual(len([1 for p,b in Upstream.calls if p=='/v1/chat/completions']),0)
    def test_stream_passthrough(self):
        data=self.post('/v1/chat/completions',{'messages':[{'role':'user','content':'go'}],'stream':True})
        self.assertIn(b'data: [DONE]',data)
    def test_omp_adapter_contract(self):
        p=subprocess.run(['node',str(ROOT/'test_omp_adapter.mjs'),self.base],capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)['status'],'passed')
    def test_mcp_real_process(self):
        messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{}},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'intent_state','arguments':{'action':'state'}}}]
        p=subprocess.run([sys.executable,str(ROOT/'main.py'),'--db',self.db,'mcp'],input='\n'.join(map(json.dumps,messages))+'\n',text=True,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr);responses=list(map(json.loads,p.stdout.splitlines()))
        self.assertEqual(len(responses[1]['result']['tools']),2);self.assertIn('Build service',responses[2]['result']['content'][0]['text'])

if __name__=='__main__':unittest.main(verbosity=2)
