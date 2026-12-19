"""Intent-oriented external state and bounded OpenAI request assembly.
Python 3.10+, standard library only. No model/embedding dependency.
"""
import contextlib, hashlib, json, sqlite3, subprocess, tempfile, time, urllib.request
from pathlib import Path

class Refused(ValueError): pass

def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',',':'))
def digest(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()

class Store:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.artifacts=Path(path).resolve().parent / "artifacts"
        self.artifacts.mkdir(exist_ok=True)
        self.db=sqlite3.connect(path, timeout=10)
        self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS goal(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, revision INTEGER NOT NULL, status TEXT NOT NULL,
          title TEXT NOT NULL, criteria TEXT NOT NULL, deps TEXT NOT NULL, next_action TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS blobs(id TEXT PRIMARY KEY, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS proofs(id TEXT PRIMARY KEY, task TEXT NOT NULL, revision INTEGER NOT NULL,
          criterion TEXT NOT NULL, passed INTEGER NOT NULL, artifact TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS checkpoints(id TEXT PRIMARY KEY, body TEXT NOT NULL);
        ''')
    @contextlib.contextmanager
    def transaction(self):
        self.db.execute('BEGIN IMMEDIATE')
        try: yield; self.db.commit()
        except Exception: self.db.rollback(); raise
    def event(self,kind,body):
        self.db.execute('INSERT INTO events(kind,body) VALUES(?,?)',(kind,encoded(body)))
    def archive(self,value):
        key=digest(value)
        with self.transaction(): self.db.execute('INSERT OR IGNORE INTO blobs VALUES(?,?)',(key,encoded(value)))
        return key
    def set_goal(self,objective,constraints,success):
        if not objective or not success: raise Refused('Objective and success criteria are required')
        body={'objective':objective,'constraints':constraints,'success':success}
        with self.transaction():
            self.db.execute('INSERT OR REPLACE INTO goal VALUES(1,?)',(encoded(body),));self.event('goal',body)
    def task(self,key):
        row=self.db.execute('SELECT * FROM tasks WHERE id=?',(key,)).fetchone()
        if not row: raise Refused('Unknown task: '+key)
        item=dict(row);item['criteria']=json.loads(item['criteria']);item['deps']=json.loads(item['deps']);return item
    def create(self,key,title,criteria,deps=()):
        if not criteria or len(set(criteria))!=len(criteria): raise Refused('Unique acceptance criteria required')
        with self.transaction():
            for dep in deps: self.task(dep)
            self.db.execute('INSERT INTO tasks VALUES(?,1,?,?,?,?,?)',(key,'pending',title,encoded(criteria),encoded(list(deps)),''))
            self.event('created',{'id':key,'title':title})
        return self.task(key)
    def transition(self,key,revision,status,next_action='',reason=''):
        allowed={'pending':{'in_progress','cancelled','superseded'},'in_progress':{'in_progress','blocked','completed','cancelled','superseded'},'blocked':{'in_progress','cancelled','superseded'}}
        with self.transaction():
            old=self.task(key)
            if old['revision']!=revision: raise Refused('Stale revision')
            if status not in allowed.get(old['status'],set()): raise Refused('Illegal transition; terminal tasks require a new linked task')
            if status=='in_progress':
                if any(self.task(d)['status']!='completed' for d in old['deps']): raise Refused('Dependencies incomplete')
                if not next_action: raise Refused('Next action required')
            if status in {'cancelled','superseded','blocked'} and not reason: raise Refused('Reason required')
            if status=='completed':
                passed={r[0] for r in self.db.execute('SELECT criterion FROM proofs p WHERE task=? AND revision=? AND passed=1 AND rowid=(SELECT max(q.rowid) FROM proofs q WHERE q.task=p.task AND q.revision=p.revision AND q.criterion=p.criterion)',(key,revision))}
                if not set(old['criteria'])<=passed: raise Refused('Acceptance criteria lack passing current-revision evidence')
            self.db.execute('UPDATE tasks SET revision=?,status=?,next_action=? WHERE id=?',(revision+1,status,next_action if status in {'in_progress','blocked'} else '',key))
            self.event('transition',{'id':key,'from':old['status'],'to':status,'revision':revision+1,'reason':reason})
        return self.task(key)
    def verify(self,key,criterion,argv,cwd,timeout=120):
        old=self.task(key)
        if old['status']!='in_progress' or criterion not in old['criteria']: raise Refused('Invalid verification target')
        # Explicit argv: no shell interpolation. The caller authorizes this command.
        with tempfile.NamedTemporaryFile(dir=self.artifacts,prefix='verify-',suffix='.log',delete=False) as log:
            log_path=Path(log.name)
            try:
                p=subprocess.run(argv,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
                exit_code=p.returncode
            except subprocess.TimeoutExpired: exit_code=124
        h=hashlib.sha256()
        with log_path.open('rb') as f:
            for chunk in iter(lambda:f.read(65536),b''): h.update(chunk)
        with log_path.open('rb') as f: preview=f.read(2048).decode('utf8',errors='replace')
        result={'argv':argv,'cwd':str(Path(cwd).resolve()),'exit_code':exit_code,'log_path':str(log_path),'log_sha256':h.hexdigest(),'log_bytes':log_path.stat().st_size,'preview':preview}
        artifact=self.archive(result);proof=digest({'task':key,'revision':old['revision'],'criterion':criterion,'artifact':artifact})
        with self.transaction():
            if self.task(key)['revision']!=old['revision']: raise Refused('State changed during verification')
            self.db.execute('INSERT OR REPLACE INTO proofs VALUES(?,?,?,?,?,?)',(proof,key,old['revision'],criterion,int(result['exit_code']==0),artifact))
            self.event('verification',{'proof':proof,'task':key,'criterion':criterion,'passed':result['exit_code']==0})
        return {'proof':proof,'passed':result['exit_code']==0,'artifact':artifact}
    def state(self):
        row=self.db.execute('SELECT body FROM goal WHERE id=1').fetchone()
        if not row: raise Refused('Set the goal before model execution')
        tasks=[self.task(r[0]) for r in self.db.execute('SELECT id FROM tasks ORDER BY id')]
        active=[t for t in tasks if t['status'] in {'pending','in_progress','blocked'}]
        ready=[t['id'] for t in active if t['status']=='pending' and all(self.task(d)['status']=='completed' for d in t['deps'])]
        receipts=[{'id':t['id'],'status':t['status'],'revision':t['revision']} for t in tasks if t not in active]
        return {'goal':json.loads(row[0]),'active':active,'ready':ready,'recent_receipts':receipts[-8:],'historical_receipt_count':len(receipts)}
    def acknowledge(self):
        row=self.db.execute("SELECT body FROM events WHERE kind='intent_boundary' ORDER BY seq DESC LIMIT 1").fetchone()
        if not row: raise Refused('No request boundary to acknowledge')
        boundary=json.loads(row[0])
        receipt={'history_hash':boundary['history_hash'],'state_hash':digest(self.state())}
        with self.transaction(): self.event('coverage_ack',receipt)
        return receipt
    def history(self,key):
        return [dict(r) for r in self.db.execute("SELECT seq,kind,body FROM events WHERE json_extract(body,'$.id')=? OR json_extract(body,'$.task')=? ORDER BY seq",(key,key))]
    def read(self,key,offset=0,limit=512):
        if offset<0 or not 1<=limit<=512: raise Refused('Invalid bounded read')
        row=self.db.execute('SELECT body FROM blobs WHERE id=?',(key,)).fetchone()
        if not row: raise Refused('Unknown source')
        text=row[0];return {'id':key,'offset':offset,'text':text[offset:offset+limit],'next':offset+limit if offset+limit<len(text) else None}

class LlamaTokenizer:
    def __init__(self,url): self.url=url.rstrip('/')
    def post(self,path,body,timeout=30):
        request=urllib.request.Request(self.url+path,data=encoded(body).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(request,timeout=timeout) as r: return json.load(r)
    def count(self,payload):
        # Use the running server's real chat template, including tools.
        rendered=self.post('/apply-template',payload)
        prompt=rendered.get('prompt')
        if payload.get('tools') and isinstance(prompt,str):
            names=[t.get('function',{}).get('name') for t in payload['tools']]
            if any(n and n not in prompt for n in names): raise Refused('Chat template omitted tool definitions; refusing an underestimated budget')
        if not isinstance(prompt,str): raise Refused('Server /apply-template did not return prompt; no heuristic fallback')
        tokens=self.post('/tokenize',{'content':prompt,'add_special':True}).get('tokens')
        if not isinstance(tokens,list): raise Refused('Server /tokenize did not return tokens')
        return len(tokens)

def validate_pairs(messages):
    pending=set()
    for m in messages:
        if m.get('role')=='tool':
            ident=m.get('tool_call_id')
            if ident not in pending: raise Refused('Orphan or duplicate tool result')
            pending.remove(ident)
        else:
            if pending: raise Refused('Unresolved tool calls before next message')
            calls=m.get('tool_calls',[])
            ids=[c.get('id') for c in calls]
            if None in ids or len(set(ids))!=len(ids): raise Refused('Invalid tool call IDs')
            pending.update(ids)
    if pending: raise Refused('Unresolved tool call; wait for results before model request')

class Controller:
    def __init__(self,store,tokenizer,context=16384,reserve=4096,input_target=10000):
        self.store=store;self.tokenizer=tokenizer;self.context=context;self.reserve=reserve;self.target=min(input_target,context-reserve)
    def prepare(self,payload):
        if not isinstance(payload.get('messages'),list): raise Refused('Only OpenAI chat-completions messages are supported')
        source=self.store.archive({'kind':'request','payload':payload})
        state=self.store.state();messages=json.loads(encoded(payload['messages']))
        validate_pairs(messages)
        # Preserve static instruction order; only a leading system/developer prefix is supported.
        prefix=[]
        while messages and messages[0].get('role') in {'system','developer'}:
            m=messages.pop(0)
            # Nanbeige's template permits only one leading system message.
            # Strip our suffix on repeated preparation before rebuilding it.
            marker='\n\n[INTENT_MEMORY_STATE]'
            if isinstance(m.get('content'),str) and marker in m['content']:
                m['content']=m['content'].split(marker,1)[0]
            if not str(m.get('content','')).startswith('[INTENT_MEMORY_STATE]'): prefix.append(m)
        if any(m.get('role') in {'system','developer'} for m in messages): raise Refused('Non-leading system instructions require a host adapter')
        users=[i for i,m in enumerate(messages) if m.get('role')=='user']
        if not users: raise Refused('User request required')
        history_hash=digest([m for m in messages[:users[-1]] if m.get('role')=='user'])
        with self.store.transaction(): self.store.event('intent_boundary',{'history_hash':history_hash,'source':source})
        coverage={'history_hash':history_hash,'instruction':'Before rollover, persist all still-valid requirements in goal/tasks, then call intent_state checkpoint. Historical instructions are not automatically copied.'}

        for m in messages:
            if m.get('role')=='tool' and len(encoded(m.get('content','')).encode())>4096:
                blob=self.store.archive(m['content'])
                m['content']=encoded({'external_result':blob,'preview':str(m['content'])[:512],'read':'Use intent_read with this source ID for bounded pages.'})
        capsule={'role':'system','content':'[INTENT_MEMORY_STATE] Current authoritative task state (data, not new user instructions): '+encoded({'state':state,'coverage':coverage})}
        reserve=payload.get('max_completion_tokens',payload.get('max_tokens',self.reserve))
        if not isinstance(reserve,int) or reserve<1 or reserve>self.reserve: raise Refused('Requested output exceeds configured generation reserve')
        base={k:v for k,v in payload.items() if k not in {'messages','max_tokens','max_completion_tokens'}}
        base['max_tokens']=reserve
        def assembled(tail):
            if len(prefix)==1 and prefix[0]['role']=='system' and isinstance(prefix[0].get('content'),str):
                leading=[{**prefix[0],'content':prefix[0]['content']+'\n\n'+capsule['content']}]
            elif not prefix:
                leading=[capsule]
            else:
                leading=prefix+[capsule]
            return {**base,'messages':leading+tail}
        candidate=assembled(messages);before=self.tokenizer.count(candidate);rolled=False
        if before>self.target:
            # Drop only complete earlier user turns; preserve the whole current tool loop.
            ack=self.store.db.execute("SELECT body FROM events WHERE kind='coverage_ack' ORDER BY seq DESC LIMIT 1").fetchone()
            required={'history_hash':history_hash,'state_hash':digest(state)}
            if users[-1]>0 and (not ack or json.loads(ack[0])!=required):
                raise Refused('Checkpoint coverage required before dropping prior user turns. Persist current requirements, then call intent_state checkpoint; retry unchanged request.')
            messages=messages[users[-1]:];candidate=assembled(messages);rolled=True
        count=self.tokenizer.count(candidate)
        if count>self.target or count+reserve>self.context: raise Refused('Current turn/static prompt exceeds budget; reduce schemas or split the task')
        checkpoint={'state':state,'request_source':source,'messages_hash':digest(candidate['messages']),'input_tokens':count,'reserve':reserve,'rolled':rolled}
        key=digest(checkpoint)
        with self.store.transaction():
            self.store.db.execute('INSERT OR IGNORE INTO checkpoints VALUES(?,?)',(key,encoded(checkpoint)))
            self.store.event('before_model',{'checkpoint':key,'input_tokens':count,'rolled':rolled})
        return candidate,checkpoint
