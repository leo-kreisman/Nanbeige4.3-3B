import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name('reconstruct_dory2.py')
class Reconstruction(unittest.TestCase):
 def test_roundtrip_and_reject_corruption(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);blocks=[b'GGUFtest-header',b'model-payload'];name='fixture-SB-Q4_K_XL.gguf';parts=[]
   for i,b in enumerate(blocks):
    n=f'{name}.part{i+1:03d}';(r/n).write_bytes(b);parts.append(dict(name=n,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
   data=b''.join(blocks);(r/'manifest.json').write_text(json.dumps(dict(files=[dict(filename=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),parts=parts)])))
   cmd=[sys.executable,str(SCRIPT),'--quant','Q4_K_XL','--directory',d]
   ok=subprocess.run(cmd,capture_output=True);self.assertEqual(ok.returncode,0);self.assertEqual((r/name).read_bytes(),data)
   (r/parts[0]['name']).write_bytes(b'corrupt');bad=subprocess.run(cmd,capture_output=True);self.assertNotEqual(bad.returncode,0);self.assertEqual((r/name).read_bytes(),data)
if __name__=='__main__':unittest.main()
