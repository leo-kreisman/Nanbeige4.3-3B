"""Verify official weights, split them, and publish resumable GitHub assets."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import subprocess
import urllib.parse
import urllib.request
from huggingface_hub import HfApi, hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
REPO = 'leo-kreisman/Nanbeige4.3-3B'
QUANT = 'Q3_K_L'
TAG = 'nanbeige4.3-3b-' + QUANT.lower().replace('_','-') + '-dflash2-v1'
NAME = 'Nanbeige4.3-3B-' + QUANT + '.gguf'
OUT = ROOT / 'release' / QUANT
OUT.mkdir(parents=True, exist_ok=True)

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(8*1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

info = HfApi().model_info('ngquocvinh/Nanbeige4.3-3B-GGUF', revision='9e2f08cf754a4bfee57768c5020596e693875787', files_metadata=True)
model = Path(hf_hub_download(info.id, NAME, revision=info.sha, local_dir=ROOT/'models'))
expected = next(s.lfs.sha256 for s in info.siblings if s.rfilename == NAME)
digest = sha(model)
if digest != expected:
    raise RuntimeError('Official model checksum mismatch')
assets = []
with model.open('rb') as f:
    index = 1
    while True:
        data = f.read(512*1024*1024)
        if not data:
            break
        part = OUT / (NAME + '.part%03d' % index)
        part.write_bytes(data)
        assets.append(part)
        index += 1
manifest = dict(source=info.id, revision=info.sha, filename=NAME,
                bytes=model.stat().st_size, sha256=digest,
                parts=[dict(name=p.name, bytes=p.stat().st_size, sha256=sha(p)) for p in assets])
(OUT/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
(OUT/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in assets)+digest+'  '+NAME+'\n')
(OUT/'RECONSTRUCT.md').write_text('''# Reconstruct the official GGUF

Download all numbered parts and manifest.json into one directory. These are byte chunks, not independently loadable GGUF shards.

On macOS/Linux:

```sh
cat Nanbeige4.3-3B-Q4_K_M.gguf.part* > Nanbeige4.3-3B-Q4_K_M.gguf
shasum -a 256 Nanbeige4.3-3B-Q4_K_M.gguf
```

Compare the resulting hash with manifest.json. The included reconstruct.py verifies each part and the final file on macOS, Linux and Windows. Run `python3 reconstruct.py` (Windows: `py reconstruct.py`). Load the reconstructed model using a llama.cpp build with native nanbeige support. See repository documentation for context and KV settings. Weights remain the official QAD/QAT checkpoint; no re-quantization was applied. No inference speed measurement is implied by this release.
''')
if QUANT == 'Q8_0':
    (OUT/'RECONSTRUCT.md').write_text((OUT/'RECONSTRUCT.md').read_text().replace('Q4_K_M', 'Q8_0') + '\n## Q8 deployment\n\nUse Q8_0 weights with K=q8_0, V=q8_0, Flash Attention and one slot. Start at 16384 context; test 32768 only after measuring memory. At 32K the weights plus theoretical KV payload total approximately 7.05 GiB before compute and host buffers. This is close to an 8 GB decimal budget (7.45 GiB) and is not a verified fit. Use scripts/deploy.py serve --quant Q8_0 --context 16384 --kv q8_0. For a measured 32K trial replace 16384 with 32768. No 70 tokens/s guarantee is made.\n')
(OUT/'reconstruct.py').write_text('''import hashlib, json
from pathlib import Path
r=Path(__file__).resolve().parent
m=json.loads((r/'manifest.json').read_text())
target=r/m['filename']
with target.with_suffix('.gguf.tmp').open('wb') as out:
    total=hashlib.sha256()
    for part in m['parts']:
        h=hashlib.sha256(); count=0
        with (r/part['name']).open('rb') as src:
            for block in iter(lambda: src.read(8*1024*1024), b''):
                h.update(block); total.update(block); out.write(block); count+=len(block)
        assert count==part['bytes'] and h.hexdigest()==part['sha256'], part['name']
assert total.hexdigest()==m['sha256'], 'Final checksum mismatch'
assert target.with_suffix('.gguf.tmp').stat().st_size==m['bytes']
target.with_suffix('.gguf.tmp').replace(target)
print('Verified:', target.name)
''')
path = Path(hf_hub_download(info.id, 'README.md', revision=info.sha))
(OUT/'MODEL-README.md').write_bytes(path.read_bytes())
license_path = Path('/usr/share/common-licenses/Apache-2.0')
if license_path.exists():
    (OUT/'MODEL-LICENSE').write_bytes(license_path.read_bytes())
else:
    with urllib.request.urlopen('https://www.apache.org/licenses/LICENSE-2.0.txt', timeout=30) as response:
        (OUT/'MODEL-LICENSE').write_bytes(response.read())
print('Verified and split:', NAME, flush=True)
assets += [OUT/n for n in ['manifest.json','SHA256SUMS','RECONSTRUCT.md','reconstruct.py','MODEL-LICENSE','MODEL-README.md']]
# Include the compatible official draft model in this release.
draft_name='Nanbeige4.3-3B-Dflash2-Q4_K_M.gguf'
draft_info=HfApi().model_info('Nanbeige/Nanbeige4.3-3B-Dflash2-GGUF', revision='45d094369a6b9a069431a3b2dd83dcb8bd4d32fc', files_metadata=True)
draft=Path(hf_hub_download(draft_info.id,draft_name,revision=draft_info.sha,local_dir=ROOT/'models'))
assert sha(draft)==next(s.lfs.sha256 for s in draft_info.siblings if s.rfilename==draft_name)
manifest['draft']=dict(source=draft_info.id,revision=draft_info.sha,filename=draft_name,bytes=draft.stat().st_size,sha256=sha(draft))
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
with (OUT/'SHA256SUMS').open('a') as f: f.write(sha(draft)+'  '+draft_name+'\n')
(OUT/'Q3-DFLASH2.md').write_bytes((ROOT/'docs/Q3-DFLASH2.md').read_bytes())
(OUT/'RECONSTRUCT.md').write_text((OUT/'RECONSTRUCT.md').read_text().replace('Q4_K_M','Q3_K_L').replace('official GGUF','community GGUF').replace('Weights remain the official QAD/QAT checkpoint; no re-quantization was applied.','This is a community imatrix quantization, not an official QAD/QAT release. The mirror does not re-quantize it.'))
assets += [draft,OUT/'Q3-DFLASH2.md']
# Credential material stays in process memory and is never logged or written.
env = dict(os.environ, XDG_RUNTIME_DIR='/run/user/1000', DBUS_SESSION_BUS_ADDRESS='unix:path=/run/user/1000/bus', DISPLAY=':0', GIT_TERMINAL_PROMPT='0')
cred = subprocess.run(['git','credential','fill'], input='protocol=https\nhost=github.com\n\n',text=True,capture_output=True,check=True,env=env)
secret = dict(line.split('=',1) for line in cred.stdout.splitlines() if '=' in line)['password']
def api(path, data=None, method=None):
    req=urllib.request.Request('https://api.github.com/repos/'+REPO+path,
        data=None if data is None else json.dumps(data).encode(), method=method,
        headers={'Authorization':'Bearer '+secret,'Accept':'application/vnd.github+json','Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=120) as res:
        return json.load(res)
try:
    release=api('/releases/tags/'+TAG)
except urllib.error.HTTPError as e:
    if e.code != 404: raise
    release=api('/releases',dict(tag_name=TAG,name='Nanbeige4.3-3B Q3_K_L + official DFlash2',draft=True,
        body='Community Q3_K_L weights split into 512 MiB byte chunks, bundled with the official DFlash2 Q4_K_M drafter. Download every part plus manifest.json and reconstruct.py; run the reconstruction helper to verify SHA256 and recover the GGUF. Source revision: '+info.sha+'. Model license and original card included. See repository deployment documentation.'))
existing={a['name']:a for a in api('/releases/%s/assets?per_page=100'%release['id'])}
for path in assets:
    if path.name in existing:
        if existing[path.name]['size']==path.stat().st_size:
            print('Already uploaded:',path.name,flush=True); continue
        api('/releases/assets/'+str(existing[path.name]['id']),method='DELETE')
    url=urllib.parse.urlparse(release['upload_url'].split('{')[0]+'?name='+urllib.parse.quote(path.name))
    conn=http.client.HTTPSConnection(url.hostname, timeout=600)
    conn.putrequest('POST',url.path+'?'+url.query)
    conn.putheader('Authorization','Bearer '+secret)
    conn.putheader('Content-Type','application/octet-stream')
    conn.putheader('Content-Length',str(path.stat().st_size))
    conn.endheaders()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''): conn.send(block)
    res=conn.getresponse(); response=res.read()
    if res.status != 201: raise RuntimeError('Asset upload failed: '+str(res.status))
    print('Uploaded:',path.name,flush=True)
    conn.close()
uploaded=api('/releases/%s/assets?per_page=100'%release['id'])
sizes={a['name']:a['size'] for a in uploaded}
assert all(sizes.get(p.name)==p.stat().st_size for p in assets)
release=api('/releases/'+str(release['id']),{'draft':False},method='PATCH')
(ROOT/('results/published-model-release-'+QUANT+'.json')).write_text(json.dumps(dict(url=release['html_url'],manifest=manifest),indent=2))
print('Published:',release['html_url'],flush=True)
