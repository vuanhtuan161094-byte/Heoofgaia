import hashlib,json,base64
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import distance_transform_edt,binary_dilation,binary_fill_holes,binary_erosion
ROOT=Path(__file__).resolve().parent
SOURCE_SHA='a817163c4319c488e9ec5c908617cd2608e398f4427cf04a7cd24694a8d46c2a'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(ROOT/'source.webp')==SOURCE_SHA
im=Image.open(ROOT/'source.webp').convert('RGB');assert im.size==(1024,1535)
a=np.asarray(im,dtype=np.float32); h,w=a.shape[:2]
r,g,b=a.transpose(2,0,1)
# Estimate matte only near silhouette; opaque interior remains fixed.
shape=(r>105)&(r>g-15)
core=binary_erosion(shape,iterations=2)
bg=(g>r+85)&(g>b+85)
_,inds=distance_transform_edt(~core,return_indices=True)
f=a[tuple(inds)]; back=np.median(a[:,:80],axis=(0,1)); d=f-back
alpha=np.clip(np.sum((a-back)*d,axis=2)/np.maximum(np.sum(d*d,axis=2),1),0,1)
alpha[core]=1; alpha[bg & ~binary_dilation(core,iterations=3)]=0
alpha[(~binary_dilation(core,iterations=4)) | (alpha<.035)]=0
# Invert compositing on partial alpha, suppress remaining green spill.
color=np.clip((a-(1-alpha[...,None])*back)/np.maximum(alpha[...,None],.035),0,255)
edge=np.clip((1-alpha)*2.2,0,.85)[...,None]
color=color*(1-edge)+f*edge
color[:,:,1]=np.minimum(color[:,:,1],np.maximum(color[:,:,0],color[:,:,2])+2)
# Conservative garment exclusion: polygons include straps and seams.
garment=Image.new('L',(w,h));draw=ImageDraw.Draw(garment)
draw.polygon([(429,244),(444,244),(444,257),(430,305),(450,335),(507,389),(571,315),(559,254),(568,245),(582,252),(591,313),(608,337),(620,364),(616,393),(601,407),(568,413),(512,406),(460,413),(415,406),(397,391),(395,366),(411,333),(423,306)],fill=255)
draw.polygon([(386,566),(413,581),(457,604),(510,615),(560,602),(626,569),(637,597),(612,620),(580,644),(548,666),(521,687),(499,687),(480,674),(452,645),(415,622),(374,592)],fill=255)
protect=np.asarray(garment.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)),dtype=np.float32)/255
skin=(1-protect)*alpha
# Reduce strong red shadows rather than flatten all skin; tame highlights mildly.
red=np.maximum(color[:,:,0]-color[:,:,1]-27,0)
color[:,:,0]-=skin*(.11*red+1.5)
color[:,:,1]+=skin*(.13*red-1.0)
color[:,:,2]+=skin*(.065*red-1.3)
col=np.clip(color,0,255).astype(np.uint8)
sh=np.asarray(Image.fromarray(col).filter(ImageFilter.UnsharpMask(radius=1.1,percent=42,threshold=3)),dtype=np.float32)
# Sharpen internal detail only, not the alpha silhouette or background.
interior=(distance_transform_edt(core)>3)[...,None]
col=np.where(interior,sh,col).clip(0,255).astype(np.uint8)
alpha8=np.rint(alpha*255).astype(np.uint8); col[alpha8==0]=0
rgba=np.dstack([col,alpha8]); rgba=np.pad(rgba,((0,1),(0,0),(0,0)))
body=Image.fromarray(rgba,'RGBA');body.save(ROOT/'master_body.png',optimize=True)
body.getchannel('A').save(ROOT/'body_alpha.png');mask=body.getchannel('A').point(lambda p:255 if p>=128 else 0);mask.save(ROOT/'body_mask.png')
# Region masks are authoring aids, not final per-garment occlusion masks.
regions={'head':[(425,12),(590,12),(590,216),(425,216)],'torso':[(408,213),(603,213),(650,630),(356,630)],'lower':[(350,565),(657,565),(657,1008),(350,1008)],'feet':[(360,1340),(585,1340),(585,1510),(360,1510)],'arms':[(284,245),(411,245),(408,530),(358,675),(365,832),(280,832)],'arm_right':[(600,245),(723,245),(731,832),(650,832),(660,675),(605,530)]}
for name,pts in regions.items():
 m=Image.new('L',body.size);ImageDraw.Draw(m).polygon(pts,fill=255);Image.fromarray(np.minimum(np.asarray(m),np.asarray(mask))).save(ROOT/f'zone_{name}.png')
anchors={'head_top':[509,27],'chin':[508,206],'ear_image_left':[443,140],'ear_image_right':[574,140],'eye_image_left_est':[478,116],'eye_image_right_est':[538,116],'mouth_est':[508,175],'neck_base':[508,258],'shoulder_image_left':[381,269],'shoulder_image_right':[630,269],'waist_image_left':[432,480],'waist_image_right':[581,480],'hip_image_left':[360,650],'hip_image_right':[652,650],'elbow_image_left':[367,493],'elbow_image_right':[642,493],'wrist_image_left':[324,691],'wrist_image_right':[687,691],'knee_image_left':[458,960],'knee_image_right':[549,960],'ankle_image_left':[423,1354],'ankle_image_right':[525,1354],'foot_image_left':[420,1488],'foot_image_right':[528,1488]}
# diagnostic preview from actual PNG, not generated artwork
preview=Image.new('RGB',(1024,1536),'#b8b4b1');preview.paste(body,(0,0),body);d=ImageDraw.Draw(preview)
for name,(x,y) in anchors.items():d.ellipse((x-4,y-4,x+4,y+4),fill='#23557a',outline='white',width=1)
preview.save(ROOT/'anchors.png')
for name,bgcolor in [('light','#f7f4ef'),('neutral','#b8b4b1'),('dark','#292b35')]:
 p=Image.new('RGB',body.size,bgcolor);p.paste(body,(0,0),body);p.save(ROOT/f'preview_{name}.png')
old=Image.fromarray(np.dstack([a.astype('uint8'),alpha8]),'RGBA');p=Image.new('RGB',body.size,'#b8b4b1');p.paste(old,(0,0),old);p.save(ROOT/'before_neutral.png')
encoded=base64.b64encode((ROOT/'master_body.png').read_bytes()).decode()
html='''<!doctype html><html lang="vi"><meta charset="utf-8"><title>Master Body | Golden candidate</title><style>body{margin:0;background:#e8e3de;font:16px system-ui;color:#322c35}main{display:flex;justify-content:center;gap:24px;padding:20px;align-items:flex-start}#stage{height:min(90vh,900px);aspect-ratio:2/3;background:#b8b4b1}img{display:block;width:100%;height:100%;object-fit:contain}button{padding:10px;margin:4px;border:1px solid #aaa;border-radius:6px;background:white;cursor:pointer}aside{max-width:280px} @media(max-width:650px){main{flex-direction:column;align-items:center}#stage{height:auto;width:min(90vw,500px)}}</style><main><div id="stage"><img alt="Master Body" src="data:image/png;base64,'''+encoded+'''"></div><aside><h2>Master Body</h2><p>Kiểm tra alpha và màu da · 1024 × 1536 · không đổi hình thể.</p><button data-bg="#f7f4ef">Sáng</button><button data-bg="#b8b4b1">Trung tính</button><button data-bg="#292b35">Tối</button><p>Ứng viên chờ nghiệm thu mỹ thuật. Không phải gameplay.</p></aside></main><script>for(const b of document.querySelectorAll('button'))b.onclick=()=>document.querySelector('#stage').style.background=b.dataset.bg;</script></html>'''
(ROOT/'index.html').write_text(html)
manifest={'source_sha256':SOURCE_SHA,'source_canvas':[1024,1535],'canvas':[1024,1536],'padding_bottom_px':1,'resampling':False,'geometry_transform':'identity','style':'Luxury Manhwa Couture','gate':'VISUAL_REVIEW_PENDING','anchors':anchors,'anchor_note':'manual estimates; image left/right; blank-face anchors estimated','occlusion_note':'approximate body-zone masks only; per-item occlusion not validated; bikini baked in','alpha_method':'green key with nearest core color edge estimate','opaque_pixels':int((alpha8==255).sum()),'partial_alpha_pixels':int(((alpha8>0)&(alpha8<255)).sum()),'transparent_pixels':int((np.asarray(body.getchannel('A'))==0).sum()),'assets':{p.name:sha(p) for p in [ROOT/n for n in ['master_body.png','body_alpha.png','body_mask.png','anchors.png','before_neutral.png']+[f'zone_{n}.png' for n in regions]+[f'preview_{n}.png' for n in ['light','neutral','dark']]]}}
(ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:v for k,v in manifest.items() if k not in ('anchors','assets')},indent=2))
