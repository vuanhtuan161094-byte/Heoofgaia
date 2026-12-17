"""AP03 source-derived face patches. No body resampling. Review masks are hand traced."""
import json, hashlib, math, base64
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageChops
import numpy as np
HERE=Path(__file__).resolve().parent
BODY=HERE/'master_body.png'; SOURCE=HERE/'face_source.png'
SIZE=(1024,1536); BODY_SHA='eeaacf8cd520408ce076a64ebc126d4600d93fb2441ad82f523f7ab2c8dc9ea6'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def build():
 assert sha(BODY)==BODY_SHA
 body=Image.open(BODY).convert('RGBA'); donor=Image.open(SOURCE).convert('RGB'); w,h=donor.size
 # Source landmarks manually measured on the visible art at the 1248 design coordinate system; normalize to actual source pixels.
 src=np.array([[457,590],[789,590],[627,899]],float)*w/1248
 # The mouth is still a candidate landmark; align to the two eye anchors and a natural mouth location, not the outline of the donor skull.
 dst=np.array([[478,116],[538,116],[509,172]],float)
 uc=src-src.mean(0);vc=dst-dst.mean(0); k=float((uc*vc).sum()/(uc*uc).sum());t=dst.mean(0)-k*src.mean(0)
 residual=np.linalg.norm(k*src+t-dst,axis=1)
 assert residual.max()<2
 inv=(1/k,0,-t[0]/k,0,1/k,-t[1]/k)
 # Drawing coordinates in the 1248 visual source; these are hand-traced not inferred by a segmenter.
 def mask(polys,blur=0):
  m=Image.new('L',(w,h));d=ImageDraw.Draw(m)
  for poly in polys:d.polygon([(round(x*w/1248),round(y*h/1248)) for x,y in poly],fill=255)
  return m.filter(ImageFilter.GaussianBlur(blur*w/1248)) if blur else m
 def ellipse_mask(ellipses,blur=0):
  m=Image.new('L',(w,h));d=ImageDraw.Draw(m)
  for b in ellipses:d.ellipse(tuple(round(z*w/1248) for z in b),fill=255)
  return m.filter(ImageFilter.GaussianBlur(blur*w/1248)) if blur else m
 def to_master(img,filter=Image.Resampling.BICUBIC): return img.transform(SIZE,Image.Transform.AFFINE,inv,filter)
 # Use small feathered source patches, not entire head. Adjust donor midtones slightly to blend against the blank body.
 arr=np.array(donor,dtype=float); arr=np.clip(arr+np.array([1.,2.,0.]),0,255).astype('uint8'); rgb=Image.fromarray(arr,'RGB')
 def patch(m,source=rgb):
  a=source.convert('RGBA');a.putalpha(m);out=to_master(a);ar=np.array(out);ar[ar[:,:,3]==0,:3]=0;return Image.fromarray(ar,'RGBA')
 # Outer eyelids / eye makeup, including lashes. Eye openings traced within visible line art.
 eye_outer=mask([[(296,550),(337,532),(390,526),(460,530),(511,545),(548,570),(561,619),(536,642),(471,657),(408,661),(356,642),(321,607)],[(687,619),(704,570),(745,545),(798,529),(866,526),(918,536),(952,550),(927,606),(892,641),(834,659),(772,658),(718,643)]],6)
 opening=mask([[(369,585),(394,576),(423,571),(454,572),(483,578),(513,590),(542,611),(508,616),(469,620),(432,617),(401,608),(379,597)],[(704,612),(728,591),(756,579),(790,572),(822,572),(850,577),(875,586),(865,599),(842,610),(810,618),(772,619),(735,616)]],1.2)
 # Occluded sclera is an explicit neutral reconstruction, not recovered pixels.
 sclera=Image.new('RGB',(w,h),(247,235,231)); sclera_arr=np.array(sclera); donor_arr=np.array(rgb)
 iris_region=ellipse_mask([(416,542,499,625),(748,542,831,625)],1.5)
 iris_visible=ImageChops.multiply(iris_region,opening)
 # Opening pixels outside iris keep source sclera; under iris use reconstructed off-white.
 fill=np.array(iris_region)>80;sclera_arr[~fill]=donor_arr[~fill];sclera=Image.fromarray(sclera_arr)
 lid_mask=ImageChops.multiply(eye_outer,ImageChops.invert(opening))
 brows=mask([[(283,505),(315,483),(354,468),(400,463),(451,471),(504,489),(550,515),(574,541),(546,545),(502,528),(449,513),(394,503),(340,502)],[(674,540),(697,514),(744,486),(801,471),(852,462),(902,471),(952,495),(963,507),(917,501),(865,503),(810,513),(751,528),(701,545)]],5)
 nose=ellipse_mask([(557,678,698,850)],15)
 lips=mask([[(505,876),(547,851),(584,851),(626,856),(668,850),(708,860),(745,878),(722,912),(692,940),(650,952),(607,953),(564,936),(530,910)]],8)
 # face-wide makeup is not baked into body; extract just the two blush regions as soft source patches.
 blush=ellipse_mask([(340,628,480,769),(766,628,906,769)],23)
 layers=[('blush','main',39,patch(blush)),('nose','main',40,patch(nose)),('lips','main',42,patch(lips)),('eyes','sclera',42,patch(opening,sclera)),('iris','main',43,patch(iris_visible)),('eyes','lid',44,patch(lid_mask)),('brows','main',45,patch(brows))]
 clip=to_master(opening);clip_bin=clip.point(lambda x:255 if x else 0)
 for slot,role,z,im in layers:
  if slot=='iris':im.putalpha(ImageChops.multiply(im.getchannel('A'),clip_bin))
 out=HERE/'layers';out.mkdir(exist_ok=True)
 records=[]
 for slot,role,z,im in layers:
  name=f'{slot}_{role}.png';im.save(out/name);records.append({'slot':slot,'role':role,'z':z,'file':name,'sha256':sha(out/name),'bbox':list(im.getchannel('A').getbbox())})
 clip=to_master(opening);clip.save(HERE/'eye_opening_mask.png')
 clip.point(lambda x:255 if x else 0).save(HERE/'eye_clip_mask.png')
 # Source crop at native pixels retained. All output art confined to defined face zone.
 comp=body.copy()
 for _,_,_,im in sorted(layers,key=lambda l:l[2]):comp.alpha_composite(im)
 comp.save(HERE/'composite.png')
 b=np.array(body);a=np.array(comp);delta=np.any(b!=a,axis=2);outside=delta.copy();outside[20:224,420:596]=False;assert not outside.any()
 report={'bodySha256':sha(BODY),'sourceSha256':sha(SOURCE),'sourceCanvas':[w,h],'canonicalCanvas':list(SIZE),'sourceLandmarks':src.tolist(),'targetLandmarks':dst.tolist(),'registration':{'scale':k,'translation':t.tolist(),'residualPx':residual.tolist(),'maxResidualPx':float(residual.max())},'layers':records,'eyeMaskSha256':sha(HERE/'eye_opening_mask.png'),'eyeClipMaskSha256':sha(HERE/'eye_clip_mask.png'),'changedPixels':int(delta.sum()),'changedOutsideFace':int(outside.sum()),'limitations':['Manual masks and feathered source skin patches; not semantic decomposition of all features.','Visible iris fragment only; occluded iris not reconstructed. Sclera behind iris is neutral reconstruction.','Lashes and eyeliner remain in lid layer.','Provisional landmarks, visual and cross-fit approval pending.']}
 (HERE/'report.json').write_text(json.dumps(report,indent=2));return report
if __name__=='__main__':print(json.dumps(build(),indent=2))
