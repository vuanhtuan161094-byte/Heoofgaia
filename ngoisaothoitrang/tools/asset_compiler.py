"""Strict fixed-canvas compiler. Candidate output, never an approval."""
import argparse,json,re,math
from pathlib import Path
from PIL import Image,ImageChops
import numpy as np
from reference_builder import load_contract,sha,MASTER
from asset_extractor import apply_matte
ID=re.compile(r'^[a-zA-Z0-9_-]{1,64}$')
ROLES={'hair':{'back':10,'front':60,'side_back':11,'side_front':61},'eyes':{'sclera':42,'lid':44},'iris':{'main':43},'lashes':{'main':46},'cape':{'back':8,'front':54},'coat':{'back':12,'front':55},'dress':{'back':12,'front':50}}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def ident(s): require(isinstance(s,str) and ID.fullmatch(s),'invalid ID');return s
def safe(base,name):
    p=(base/name).resolve();require(p.is_relative_to(base.resolve()) and p.is_file(),'invalid source path');return p
def canonical(im,placement,r):
    W,H=load_contract()['canvas']; x,y,x1,y1=r['box']; s=r['scale']
    mode=placement.get('mode'); out=Image.new('RGBA',(W,H))
    metrics={'mode':mode}
    if mode=='master':
        require(im.size==(W,H),'master canvas mismatch');out=im.copy()
    elif mode=='exact_reference':
        require(im.size==((x1-x)*s,(y1-y)*s),'reference canvas mismatch')
        out.paste(im.resize((x1-x,y1-y),Image.Resampling.LANCZOS) if s!=1 else im,(x,y))
    elif mode=='registered_crop':
        require(placement.get('anchorsConfirmed') is True,'landmarks not confirmed')
        a=placement.get('sourceAnchors',{})
        target=json.loads((MASTER/'manifest.json').read_text())['anchors']
        require(len(a)>=2 and set(a)<=set(r['anchors']),'invalid anchors')
        u=np.asarray(list(a.values()),float);v=np.asarray([target[k] for k in a],float)
        require(u.shape==v.shape and u.shape[1]==2 and np.isfinite(u).all(),'invalid landmarks')
        require(((u>=0)&(u<np.asarray(im.size))).all(),'landmark outside source')
        uc=u-u.mean(0);vc=v-v.mean(0);den=(uc*uc).sum()
        require(den>1,'degenerate landmarks');k=float((uc*vc).sum()/den)
        require(.08<=k<=4,'scale outside limits')
        t=v.mean(0)-k*u.mean(0);err=np.linalg.norm(k*u+t-v,axis=1)
        require(float(err.max())<=2.0,'anchor residual > 2 px')
        bb=im.getchannel('A').getbbox();require(bb is not None,'empty source')
        require(k*bb[0]+t[0]>=0 and k*bb[1]+t[1]>=0 and k*bb[2]+t[0]<=W and k*bb[3]+t[1]<=H,'clipped registration')
        out=im.transform((W,H),Image.Transform.AFFINE,(1/k,0,-t[0]/k,0,1/k,-t[1]/k),Image.Resampling.BICUBIC)
        metrics.update(scale=k,translation=t.tolist(),maxResidualPx=float(err.max()),anchorCount=len(a))
    else: raise ValueError('unknown placement')
    b=out.getchannel('A').getbbox()
    require(b and b[0]>=x and b[1]>=y and b[2]<=x1 and b[3]<=y1,'asset outside reference workspace')
    return out,metrics
def compile_asset(spec_path,out):
    spec_path=Path(spec_path);base=spec_path.parent;d=json.loads(spec_path.read_text());c=load_contract()
    ident(d['id']);slot=ident(d['slot'])
    require(slot in c['slots'],'unsupported slot')
    require(d['bodyVersion']==c['bodyVersion'] and d['bodySha256']==c['bodySha256'] and d['pose']==c['pose'],'body/pose mismatch')
    require(sha(MASTER/'master_body.png')==c['bodySha256'],'master changed')
    ref,z=c['slots'][slot];require(d['reference']==ref,'wrong reference')
    r=next(q for q in c['references'] if q['id']==ref)
    require(d['material'] in ('opaque','sheer','effect'),'unknown material')
    if slot in ('eyes','iris','lashes','eyeliner','eyeshadow'): ident(d.get('fitFamily'))
    if slot=='shoes': require(d.get('footProfile')==c['footProfile'],'unsupported foot profile')
    require(isinstance(d['layers'],list) and 1<=len(d['layers'])<=8,'invalid layers')
    if slot=='iris': require(all(l.get('clipMask') for l in d['layers']),'iris requires eye opening mask')
    if slot=='hair': require({'back','front'}<=set(l['role'] for l in d['layers']),'hair requires front/back')
    ids=set();prepared=[]
    for l in d['layers']:
        lid=ident(l['id']);require(lid not in ids,'duplicate layer');ids.add(lid)
        role=l['role'];allowed=ROLES.get(slot,{'main':z});require(role in allowed,'invalid role')
        p=safe(base,l['file']);im=Image.open(p)
        require(im.format=='PNG' and im.mode=='RGBA','RGBA PNG required')
        require(im.getchannel('A').getextrema()[0]==0,'missing transparent area')
        img,metrics=canonical(im,l['placement'],r)
        mask_hash=None
        if l.get('clipMask'):
            mp=safe(base,l['clipMask']['file']);mask_hash=sha(mp)
            require(mask_hash==l['clipMask']['sha256'],'clip mask checksum mismatch')
            mask=Image.open(mp);require(mask.mode=='L' and mask.size==img.size,'clip mask invalid')
            img=apply_matte(img,mask)
        a=img.getchannel('A');bb=a.getbbox();require(bb is not None,'empty layer')
        arr=np.asarray(img);opaque=arr[:,:,3]>128
        # Reject obvious green spill on opaque pixels; legitimate green fabrics need manual review, not silent correction.
        rgb=arr[:,:,:3].astype(np.int16);green=(rgb[:,:,1]>200)&(rgb[:,:,1]-np.maximum(rgb[:,:,0],rgb[:,:,2])>100)&opaque
        require(not green.any() or l.get('greenMaterialReviewed') is True,'strong green spill or green fabric not reviewed')
        prepared.append((lid,role,allowed[role],img,metrics,sha(p),mask_hash))
    result={k:d[k] for k in ('id','slot','bodyVersion','bodySha256','pose','reference','material')}
    result.update(status='candidate',schemaVersion=2,sourceSpecSha256=sha(spec_path),canvas=c['canvas'],layers=[])
    for k in ('fitFamily','footProfile','conflicts','requires'):
        if k in d: result[k]=d[k]
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    for lid,role,z,img,metrics,source_hash,mask_hash in prepared:
        name=lid+'.png';img.save(out/name)
        result['layers'].append({'id':lid,'role':role,'z':z,'file':name,'sha256':sha(out/name),'sourceSha256':source_hash,'clipMaskSha256':mask_hash,'bbox':list(img.getchannel('A').getbbox()),'registration':metrics})
    (out/'item.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('spec');p.add_argument('output');a=p.parse_args();print(json.dumps(compile_asset(a.spec,a.output)))
