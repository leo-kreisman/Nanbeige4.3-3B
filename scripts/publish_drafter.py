"""Mirror the official DFlash2 drafter with provenance and checksum verification."""
import hashlib, http.client, json, os, subprocess, urllib.parse, urllib.request, urllib.error
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download
ROOT=Path(__file__).resolve().parents[1]
REPO='leo-kreisman/Nanbeige4.3-3B'
QUANT='Dflash2-Q4_K_M'
TAG='nanbeige4.3-3b-dflash2-q4-k-m-v1'
NAME='Nanbeige4.3-3B-Dflash2-Q4_K_M.gguf'
OUT=ROOT/'release'/QUANT
OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
    return h.hexdigest()
info=HfApi().model_info('Nanbeige/Nanbeige4.3-3B-Dflash2-GGUF',files_metadata=True)
model=Path(hf_hub_download(info.id,NAME,revision=info.sha,local_dir=ROOT/'models'))
expected=next(s.lfs.sha256 for s in info.siblings if s.rfilename==NAME)
digest=sha(model)
assert digest==expected,'Official SHA256 mismatch'
assert model.open('rb').read(4)==b'GGUF','Invalid GGUF magic'
manifest=dict(source=info.id,revision=info.sha,filename=NAME,bytes=model.stat().st_size,sha256=digest)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(OUT/'SHA256SUMS').write_text(digest+'  '+NAME+'\n')
card=Path(hf_hub_download(info.id,'README.md',revision=info.sha))
(OUT/'MODEL-README.md').write_bytes(card.read_bytes())
(OUT/'MODEL-LICENSE').write_bytes(Path('/usr/share/common-licenses/Apache-2.0').read_bytes())
(OUT/'DFLASH2.md').write_bytes((ROOT/'docs/DFLASH2.md').read_bytes())
assets=[model]+[OUT/n for n in ['manifest.json','SHA256SUMS','MODEL-README.md','MODEL-LICENSE','DFLASH2.md']]
print('Verified official GGUF:',manifest,flush=True)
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
    release=api('/releases',dict(tag_name=TAG,name='Nanbeige4.3-3B official DFlash2 Q4_K_M drafter',draft=True,
        body='Official DFlash2 Q4_K_M drafter, a single GGUF file. Download the GGUF and SHA256SUMS. See DFLASH2.md for target pairing and llama-server flags. Source revision: '+info.sha+'. Model license and original card included. See repository deployment documentation.'))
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
