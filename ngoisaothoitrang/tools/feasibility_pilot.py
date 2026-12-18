"""R2 CPU feasibility pilot: selective shoe recolor, no new silhouette or body changes."""
import argparse, hashlib, json, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image
from factory_core import ROOT, BODY, C, sha, produce, compose, export, save
from factory_r2 import build_r2


def rose_shoes(im):
    p=np.array(im.convert('RGBA')); rgb=p[:,:,:3].astype(np.float32)/255
    hsv=np.array(im.convert('RGB').convert('HSV')).astype(np.float32)
    h,s=hsv[:,:,0]*360/255,hsv[:,:,1]/255
    # Feather the hue gate to preserve gold, skin, achromatic highlights and alpha.
    mask=np.clip((h-180)/24,0,1)*np.clip((270-h)/24,0,1)*np.clip((s-.08)/.24,0,1)
    dst=hsv.copy(); dst[:,:,0]=345*255/360; dst[:,:,1]*=.71
    new=np.array(Image.fromarray(dst.round().astype('uint8'),'HSV').convert('RGB')).astype(np.float32)/255
    p[:,:,:3]=np.round(255*(rgb*(1-mask[:,:,None])+new*mask[:,:,None])).astype('uint8')
    return Image.fromarray(p)


def run(out,library):
    if out.exists(): raise ValueError('fresh output required')
    start=time.perf_counter(); old=build_r2(library,out); base_s=time.perf_counter()-start
    source=old['paths']['ballet']; raw=Image.open(source/'inputs/main.png').convert('RGBA')
    t=time.perf_counter(); variant=rose_shoes(raw)
    assert raw.getchannel('A').tobytes()==variant.getchannel('A').tobytes()
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp); variant.save(p/'main.png'); job=json.loads((source/'inputs/job.json').read_text())
        job.update(id='ballet_rose',origin='R2 ballet selective recolor, not new design',derivedFrom=source.name,derivedSourceSha256=sha(source/'inputs/main.png'),pipeline='R2-feasibility-1')
        new=produce(job,p,library)
    variant_s=time.perf_counter()-t
    ids=[new if k=='ballet' else old['paths'][k] for k in old['looks']['amber']]
    compose(ids).save(out/'amber_rose.png')
    # Preserve original candidates; add only a colorway.
    qa=export(list(old['paths'].values())+[new],out/'pack')
    assert sha(BODY)==C['bodySha256']
    report=dict(base_seconds=round(base_s,3),variant_seconds=round(variant_s,3),total_seconds=round(time.perf_counter()-start,3),bodySha256=sha(BODY),candidate_count=20,distinct_new_silhouettes=0,new_colorways=1,variant_revision=new.name,qa=qa,artGate='OPEN')
    save(out/'pilot.json',report); print(json.dumps(report,indent=2)); return report

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); p.add_argument('--library',type=Path,default=ROOT/'build/factory/library'); args=p.parse_args(); run(args.out,args.library)
