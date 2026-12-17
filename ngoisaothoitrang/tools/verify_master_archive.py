"""Verify locally supplied V2 or V3 archive against recorded SHA256, without extraction."""
import hashlib,json,struct,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
record=json.loads((root/'evidence/master_reconstruction_v3.json').read_text())
p=Path(sys.argv[1]); key=next((k for k in ('v2','v3') if record[k]['archive']==p.name),None)
if key is None: raise SystemExit('Unknown archive name')
r=record[key]
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())==r['archiveSha256'],'archive hash mismatch'
with zipfile.ZipFile(p) as z:
    if key=='v2':
        prefix='avatar_v2/'; m=json.loads(z.read(prefix+'contract.json')); assets={v['file']:v['sha256'] for v in m['assets'].values()}; ref='master_v1_reference.png'
    else:
        prefix='master_exact_v3/'; raw=z.read(prefix+'manifest.json'); assert sha(raw)==r['manifestSha256']; m=json.loads(raw); assets={'assets/'+n+'.png':h for n,h in r['assets'].items()}; ref='reference.png'
    assert sha(z.read(prefix+ref))==record['referenceSha256']
    for f,h in assets.items():
        data=z.read(prefix+f); assert sha(data)==h,f
        assert data[:8]==bytes.fromhex('89504e470d0a1a0a'),f
        w,h,depth,color=struct.unpack('>IIBB',data[16:26]);assert (w,h,depth,color)==(1024,1536,8,6),f
print(json.dumps({'archive':p.name,'verified_layers':len(assets),'gate':'OPEN'}))
