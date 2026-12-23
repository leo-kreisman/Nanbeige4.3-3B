"""Resumable parallel HTTP-range download using the pinned Dory source lock."""
import concurrent.futures,hashlib,json,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
lock=json.loads((ROOT/'configs/dory2/source-lock.json').read_text())
base=ROOT/'models/dory2';base.mkdir(parents=True,exist_ok=True)
CHUNK=64*1024*1024
jobs=[]
for f in lock['files']:
 target=base/f['filename']
 if target.exists() and target.stat().st_size==f['bytes']:continue
 for start in range(0,f['bytes'],CHUNK):jobs.append((f,start,min(start+CHUNK,f['bytes'])-1))
def piece(job):
 f,start,end=job;folder=base/'.ranges'/f['filename'];folder.mkdir(parents=True,exist_ok=True);part=folder/str(start)
 if part.exists() and part.stat().st_size==end-start+1:return
 url='https://huggingface.co/'+lock['source']+'/resolve/'+lock['revision']+'/'+f['filename']+'?download=true&range_start='+str(start)
 for attempt in range(5):
  try:
   req=urllib.request.Request(url,headers={'Range':f'bytes={start}-{end}'})
   with urllib.request.urlopen(req,timeout=120) as response:
    if response.status!=206 or response.headers.get('Content-Range')!=f'bytes {start}-{end}/{f["bytes"]}':raise RuntimeError('Server did not honor exact byte range')
    count=0
    with part.with_suffix('.partial').open('wb') as output:
     while True:
      b=response.read(1024*1024)
      if not b:break
      output.write(b);count+=len(b)
   if count!=end-start+1:raise RuntimeError('Incomplete range')
   part.with_suffix('.partial').replace(part);return
  except Exception:
   if attempt==4:raise
   time.sleep(2**attempt)
with concurrent.futures.ThreadPoolExecutor(max_workers=32) as pool:
 for n,_ in enumerate(pool.map(piece,jobs),1):
  if n%10==0:print(f'RANGES {n}/{len(jobs)}',flush=True)
for f in lock['files']:
 target=base/f['filename'];h=hashlib.sha256()
 if not target.exists():
  tmp=target.with_suffix('.gguf.partial')
  with tmp.open('wb') as output:
   for start in range(0,f['bytes'],CHUNK):
    with (base/'.ranges'/f['filename']/str(start)).open('rb') as src:
     for b in iter(lambda:src.read(8*1024*1024),b''):h.update(b);output.write(b)
  if tmp.stat().st_size!=f['bytes'] or h.hexdigest()!=f['sha256']:raise RuntimeError('Final hash mismatch '+f['filename'])
  tmp.replace(target)
 else:
  with target.open('rb') as src:
   for b in iter(lambda:src.read(8*1024*1024),b''):h.update(b)
  if h.hexdigest()!=f['sha256']:raise RuntimeError('Existing model hash mismatch')
 print('VERIFIED '+f['filename'],flush=True)
print('ALL DOWNLOADS VERIFIED',flush=True)
