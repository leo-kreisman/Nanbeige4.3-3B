"""Publish verified Dory GGUF byte chunks to a dedicated GitHub release."""
import hashlib,http.client,json,os,subprocess,urllib.request,urllib.parse,urllib.error,concurrent.futures
from pathlib import Path
from huggingface_hub import hf_hub_download
ROOT=Path(__file__).resolve().parents[1]
REPO='leo-kreisman/Nanbeige4.3-3B'; TAG='dory2-4b-gguf-v1'
lock=json.loads((ROOT/'configs/dory2/source-lock.json').read_text())
out=ROOT/'release/dory2';out.mkdir(parents=True,exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as src:
  for b in iter(lambda:src.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
env=os.environ.copy();uid=os.getuid();env.update(DISPLAY=':1',XDG_RUNTIME_DIR=f'/run/user/{uid}',DBUS_SESSION_BUS_ADDRESS=f'unix:path=/run/user/{uid}/bus',GIT_TERMINAL_PROMPT='0')
c=subprocess.run(['git','credential','fill'],input='protocol=https\nhost=github.com\n\n',capture_output=True,text=True,env=env,check=True)
secret=dict(x.split('=',1) for x in c.stdout.splitlines() if '=' in x)['password']
def api(path,data=None,method=None):
 req=urllib.request.Request('https://api.github.com/repos/'+REPO+path,data=None if data is None else json.dumps(data).encode(),method=method,headers={'Authorization':'Bearer '+secret,'Accept':'application/vnd.github+json','Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=120) as response:return json.load(response)
try:release=api('/releases/tags/'+TAG)
except urllib.error.HTTPError as e:
 if e.code!=404:raise
 candidates=api('/releases?per_page=100')
 prior=next((r for r in candidates if r['tag_name']==TAG),None)
 release=prior or api('/releases',{'tag_name':TAG,'name':'Dory 2.0 4B — IQ4, Q4, Q5 and Q8 GGUF','draft':True,'make_latest':'false','body':'NVIDIA Dory 2.0 4B, community SuperBolt quantizations mirrored without modification. OpenMDW-1.1 license and origin notices included. Download the numbered chunks for ONE variant, manifest.json and reconstruct_dory2.py. See docs/DORY2-GGUF.md for the required Dory-enabled llama.cpp build and loop/cache settings. No Mac throughput claim. Source revision: '+lock['revision']})
existing={a['name']:a for a in api('/releases/'+str(release['id'])+'/assets?per_page=100')}
def upload(path):
 digest='sha256:'+sha(path);old=existing.get(path.name)
 if old:
  if old['size']==path.stat().st_size and old.get('digest')==digest:
   print('VERIFIED EXISTING '+path.name,flush=True);return
  raise RuntimeError('Existing asset differs or lacks verified digest: '+path.name)
 url=urllib.parse.urlparse(release['upload_url'].split('{')[0]+'?name='+urllib.parse.quote(path.name))
 conn=http.client.HTTPSConnection(url.hostname,timeout=600)
 conn.putrequest('POST',url.path+'?'+url.query);conn.putheader('Authorization','Bearer '+secret);conn.putheader('Content-Type','application/octet-stream');conn.putheader('Content-Length',str(path.stat().st_size));conn.endheaders()
 with path.open('rb') as src:
  for b in iter(lambda:src.read(4*1024*1024),b''):conn.send(b)
 res=conn.getresponse();body=res.read();conn.close()
 if res.status!=201:raise RuntimeError('Upload failed status '+str(res.status))
 result=json.loads(body)
 if result.get('digest')!=digest:raise RuntimeError('Remote digest mismatch: '+path.name)
 existing[path.name]=result;print('UPLOADED '+path.name,flush=True)
def upload_and_remove(part):
 upload(part);part.unlink()
manifest=dict(lock,files=[])
pool=concurrent.futures.ThreadPoolExecutor(max_workers=4)
pending=[]
for entry in lock['files']:
 model=ROOT/'models/dory2'/entry['filename']
 if not model.exists() or model.stat().st_size!=entry['bytes'] or sha(model)!=entry['sha256']:raise RuntimeError('Download/verify model first: '+model.name)
 item=dict(entry,parts=[])
 with model.open('rb') as src:
  n=0
  while True:
   data=src.read(512*1024*1024)
   if not data:break
   n+=1;part=out/(model.name+f'.part{n:03d}');part.write_bytes(data)
   item['parts'].append({'name':part.name,'bytes':len(data),'sha256':sha(part)})
   pending.append(pool.submit(upload_and_remove,part))
   if len(pending)>=4:pending.pop(0).result()
 manifest['files'].append(item)
for future in pending:future.result()
pool.shutdown()
(ROOT/'configs/dory2/release-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for name,source in [('reconstruct_dory2.py',ROOT/'scripts/reconstruct_dory2.py'),('MODEL-LICENSE.txt',ROOT/'configs/dory2/MODEL-LICENSE.txt'),('DORY2-GGUF.md',ROOT/'docs/DORY2-GGUF.md')]:
 (out/name).write_bytes(source.read_bytes())
card=Path(hf_hub_download(lock['source'],'README.md',revision=lock['revision']))
(out/'QUANTIZER-MODEL-CARD.md').write_bytes(card.read_bytes())
base=Path(hf_hub_download('nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF','README.md',revision=lock['official_revision']))
(out/'NVIDIA-MODEL-CARD.md').write_bytes(base.read_bytes())
for name in ['manifest.json','reconstruct_dory2.py','MODEL-LICENSE.txt','DORY2-GGUF.md','QUANTIZER-MODEL-CARD.md','NVIDIA-MODEL-CARD.md']:upload(out/name)
release=api('/releases/'+str(release['id']),{'draft':False,'make_latest':'false'},'PATCH')
receipt={'url':release['html_url'],'assets':[{k:a.get(k) for k in ['name','size','digest','browser_download_url']} for a in api('/releases/'+str(release['id'])+'/assets?per_page=100')]}
(ROOT/'configs/dory2/publication-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PUBLISHED '+release['html_url'],flush=True)
