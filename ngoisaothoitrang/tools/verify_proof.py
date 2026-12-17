"""Check real imported proof bytes; never turn this into a visual acceptance claim."""
import json,hashlib,struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]; d=root/'evidence'/'avatar_v2'
if not (d/'contract.json').is_file(): raise SystemExit('BLOCKED: import actual local proof archive first')
contract=json.loads((d/'contract.json').read_text()); assert contract['canvas']==[1024,1536]
for key,a in contract['assets'].items():
    p=(d/a['file']).resolve(); assert p.is_relative_to(d.resolve()),key
    data=p.read_bytes(); assert hashlib.sha256(data).hexdigest()==a['sha256'],key
    assert data[:8]==b'\x89PNG\r\n\x1a\n',key
    w,h,depth,color=struct.unpack('>IIBB',data[16:26]); assert [w,h]==contract['canvas'] and depth==8 and color==6,key
assert hashlib.sha256((d/'master_v1_reference.png').read_bytes()).hexdigest()==json.loads((root/'evidence'/'baseline.json').read_text())['referenceSha256']
print(json.dumps({'verified_rgba_layers':len(contract['assets']),'art':'OPEN','body_geometry':'OPEN'}))
