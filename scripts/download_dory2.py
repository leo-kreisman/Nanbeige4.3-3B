import json,hashlib,concurrent.futures,argparse
from pathlib import Path
from huggingface_hub import hf_hub_download
r=Path(__file__).resolve().parents[1]
m=json.loads((r/'configs/dory2/source-lock.json').read_text())
p=argparse.ArgumentParser();p.add_argument('--quant',action='append',choices=['IQ4_XS','Q4_K_XL','Q5_K_XL','Q8_0']);args=p.parse_args()
if args.quant:m['files']=[f for f in m['files'] if any(f['filename'].endswith('-SB-'+q+'.gguf') for q in args.quant)]
def download(f):
 p=Path(hf_hub_download(m['source'],f['filename'],revision=m['revision'],local_dir=r/'models/dory2'))
 h=hashlib.sha256()
 with p.open('rb') as src:
  for b in iter(lambda:src.read(8*1024*1024),b''):h.update(b)
 if p.stat().st_size!=f['bytes'] or h.hexdigest()!=f['sha256']:raise RuntimeError('Checksum mismatch: '+p.name)
 print('VERIFIED '+p.name,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(download,m['files']))
print('ALL DOWNLOADS VERIFIED',flush=True)
