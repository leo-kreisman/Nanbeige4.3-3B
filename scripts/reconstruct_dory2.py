"""Reconstruct and verify one Dory GGUF from the downloaded release chunks."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--quant',required=True,choices=['IQ4_XS','Q4_K_XL','Q5_K_XL','Q8_0']);p.add_argument('--directory',type=Path,default=Path('.'));a=p.parse_args()
m=json.loads((a.directory/'manifest.json').read_text());f=next(x for x in m['files'] if x['filename'].endswith('-SB-'+a.quant+'.gguf'));dest=a.directory/f['filename'];tmp=dest.with_suffix('.gguf.partial');total=hashlib.sha256();count=0
with tmp.open('wb') as output:
 for part in f['parts']:
  digest=hashlib.sha256();size=0
  with (a.directory/part['name']).open('rb') as src:
   for b in iter(lambda:src.read(8*1024*1024),b''):output.write(b);digest.update(b);total.update(b);size+=len(b);count+=len(b)
  if size!=part['bytes'] or digest.hexdigest()!=part['sha256']:raise RuntimeError('Part integrity failure: '+part['name'])
if count!=f['bytes'] or total.hexdigest()!=f['sha256']:raise RuntimeError('Final model integrity failure')
tmp.replace(dest);print('Verified:',dest)
