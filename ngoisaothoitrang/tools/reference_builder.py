"""Generate deterministic reference crops from immutable Master Body; no AI."""
import argparse, hashlib, json
from pathlib import Path
from PIL import Image, ImageFilter, ImageChops
ROOT=Path(__file__).resolve().parents[1]
MASTER=ROOT/'assets/master_golden_v1'
CONTRACT=ROOT/'production/contract_v2.json'
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load_contract(): return json.loads(CONTRACT.read_text())
def build(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    c=load_contract()
    assert sha(MASTER/'source.webp')==c['sourceSha256'], 'source changed'
    assert sha(MASTER/'master_body.png')==c['bodySha256'], 'master changed'
    master=Image.open(MASTER/'master_body.png'); assert master.mode=='RGBA' and list(master.size)==c['canvas']
    original=json.loads((MASTER/'manifest.json').read_text())['anchors']
    results=[]
    for r in c['references']:
        x0,y0,x1,y1=r['box']; s=r['scale']; size=((x1-x0)*s,(y1-y0)*s)
        d=out/r['id']; d.mkdir(exist_ok=True)
        im=master.crop(r['box']).resize(size,Image.Resampling.NEAREST)
        alpha=im.getchannel('A')
        sil=alpha.point(lambda v:255 if v>=128 else 0)
        outline=ImageChops.subtract(sil.filter(ImageFilter.MaxFilter(3)),sil.filter(ImageFilter.MinFilter(3)))
        for n,img in [('reference',im),('alpha',alpha),('silhouette',sil),('outline',outline)]: img.save(d/(n+'.png'))
        anchors={k:[(original[k][0]-x0)*s,(original[k][1]-y0)*s] for k in r['anchors']}
        for k,(x,y) in anchors.items(): assert 0<=x<size[0] and 0<=y<size[1], (r['id'],k)
        meta={**r,'canvas':c['canvas'],'referenceSize':list(size),'localAnchors':anchors,'bodySha256':c['bodySha256'],'pixelMapping':'master=(local/scale)+cropOrigin; nearest preview only','files':{n:sha(d/n) for n in ['reference.png','alpha.png','silhouette.png','outline.png']}}
        (d/'reference.json').write_text(json.dumps(meta,indent=2))
        results.append(meta)
    (out/'index.json').write_text(json.dumps(results,indent=2))
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default='build/refs');a=p.parse_args();print(json.dumps({'references':len(build(a.out))}))
