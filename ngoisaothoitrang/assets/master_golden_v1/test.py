import json,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import binary_fill_holes,label
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parent;m=json.loads((p/'manifest.json').read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(p/'source.webp')==m['source_sha256']
for n,h in m['assets'].items():assert sha(p/n)==h,n
im=Image.open(p/'master_body.png');assert im.mode=='RGBA' and im.size==(1024,1536)
a=np.asarray(im);alpha=a[:,:,3];assert not alpha[-1].any();assert np.array_equal(np.asarray(Image.open(p/'body_mask.png'))>=128,alpha>=128)
assert not a[alpha==0,:3].any()
for name in p.glob('zone_*.png'):assert not ((np.asarray(Image.open(name))>0)&(alpha<128)).any()
labels,count=label(alpha>=128); sizes=np.bincount(labels.ravel());sizes[0]=0
# Confirm no holes in solid garment interior, and open natural gaps.
for x,y in [(565,353),(510,640),(510,100),(510,525)]:assert alpha[y,x]==255,(x,y)
for x,y in [(300,300),(600,470),(505,1250),(20,20)]:assert alpha[y,x]==0,(x,y,alpha[y,x])
# Actual browser, not mockup. Capture stage only at equal size.
errors=[]; shots={}
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1000,'height':1000},device_scale_factor=1);page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((p/'index.html').read_text());page.locator('img').evaluate('(im)=>im.decode()');assert page.locator('img').evaluate('(im)=>[im.naturalWidth,im.naturalHeight]')==[1024,1536]
 for n,c in [('light','rgb(247, 244, 239)'),('neutral','rgb(184, 180, 177)'),('dark','rgb(41, 43, 53)')]:
  page.get_by_role('button',name={'light':'Sáng','neutral':'Trung tính','dark':'Tối'}[n]).click();assert page.locator('#stage').evaluate('(el)=>getComputedStyle(el).backgroundColor')==c
  file=p/f'runtime_{n}.png';page.locator('#stage').screenshot(path=str(file));shots[n]=sha(file)
 browser.close()
assert not errors and len(set(shots.values()))==3
report={'browser':'Chromium','backgrounds':3,'page_errors':errors,'asset_hashes_verified':len(m['assets']),'canvas':list(im.size),'bbox':list(im.getbbox()),'main_component_pixels':int(sizes.max()),'other_component_pixels':int(sizes.sum()-sizes.max()),'runtime_sha256':shots,'status':'technical checks passed; visual and garment fit pending'}
(p/'test_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
