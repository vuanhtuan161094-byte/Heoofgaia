"""Standalone Chromium proof for actual layer PNGs, not generated UI."""
from pathlib import Path
import base64,json,hashlib
from PIL import Image
import numpy as np
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parent

def data(p):return 'data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()
def make_html():
 r=json.loads((D/'report.json').read_text());layers=[dict(x,src=data(D/'layers'/x['file'])) for x in r['layers']]
 html='''<!doctype html><html lang="vi"><meta charset="utf-8"><title>AP03 · Golden Face candidate</title><style>body{margin:0;background:#e9e4df;color:#312b2c;font:16px system-ui}main{display:flex;gap:32px;justify-content:center;padding:24px}canvas{background:#dcd8d5;width:450px;height:675px;object-fit:contain}#zoom{width:420px;height:520px;object-fit:contain}aside{max-width:300px}label{display:block;padding:6px}button{margin:6px;padding:8px 12px}small{color:#756b67}</style><main><canvas id="body" width="1024" height="1536"></canvas><section><canvas id="zoom" width="185" height="245"></canvas><p><small>Face crop · actual canonical pixels · enlarged for inspection</small></p></section><aside><h2>AP03 · Golden Face</h2><p>Candidate, not commercial approval</p><div id="controls"></div><button id="all">All layers</button><button id="none">Blank</button><button id="irisOff">Iris off</button><p id="status"></p></aside></main><script>const bodySrc=BODY_DATA;const layers=LAYER_DATA;let imgs=[];let base;let enabled=new Set(layers.map(l=>l.slot));const canvas=document.querySelector('#body'),ctx=canvas.getContext('2d',{willReadFrequently:true}),zoom=document.querySelector('#zoom').getContext('2d');function draw(){ctx.clearRect(0,0,1024,1536);ctx.drawImage(base,0,0);for(const [l,img] of imgs)if(enabled.has(l.slot))ctx.drawImage(img,0,0);zoom.clearRect(0,0,185,245);zoom.drawImage(canvas,415,15,185,245,0,0,185,245);for(const el of document.querySelectorAll('input'))el.checked=enabled.has(el.value);document.querySelector('#status').textContent=enabled.size+' active logical groups';}function load(src){return new Promise((res,rej)=>{const im=new Image;im.onload=()=>res(im);im.onerror=rej;im.src=src;});}window.setSlots=(x)=>{enabled=new Set(x);if(!enabled.has('eyes'))enabled.delete('iris');draw()};window.ready=(async()=>{base=await load(bodySrc);imgs=await Promise.all(layers.sort((a,b)=>a.z-b.z).map(async l=>[l,await load(l.src)]));for(const slot of [...new Set(layers.map(l=>l.slot))]){const label=document.createElement('label');const el=document.createElement('input');el.type='checkbox';el.value=slot;el.onchange=()=>{if(el.checked)enabled.add(slot);else enabled.delete(slot);setSlots([...enabled])};label.append(el,' '+slot);document.querySelector('#controls').append(label)}document.querySelector('#all').onclick=()=>setSlots(layers.map(l=>l.slot));document.querySelector('#none').onclick=()=>setSlots([]);document.querySelector('#irisOff').onclick=()=>setSlots(layers.map(l=>l.slot).filter(x=>x!=='iris'));draw();return true;})();</script></html>'''.replace('BODY_DATA',json.dumps(data(D/'master_body.png'))).replace('LAYER_DATA',json.dumps(layers))
 (D/'index.html').write_text(html)

def run():
 make_html();r=json.loads((D/'report.json').read_text());slots=list(dict.fromkeys(x['slot'] for x in r['layers']))
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1360,'height':850});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((D/'index.html').read_text());page.evaluate('window.ready');
  get=lambda: page.evaluate("document.querySelector('#body').toDataURL()")
  page.evaluate('setSlots([])'); blank=base64.b64decode(get().split(',')[1]); (D/'runtime_blank.png').write_bytes(blank)
  page.evaluate('(s)=>setSlots(s)',slots); allb=base64.b64decode(get().split(',')[1]);(D/'runtime_full.png').write_bytes(allb);page.screenshot(path=str(D/'runtime_web.png'))
  page.evaluate('(s)=>setSlots(s)',[x for x in slots if x!='iris']); (D/'runtime_no_iris.png').write_bytes(base64.b64decode(get().split(',')[1]))
  # Only valid combinations: iris is contingent on eyes; no claim of arbitrary family compatibility.
  unique=set();count=0
  for i in range(1<<len(slots)):
   active=[s for j,s in enumerate(slots) if i>>j&1]
   if 'iris' in active and 'eyes' not in active:continue
   page.evaluate('(s)=>setSlots(s)',active);unique.add(hashlib.sha256(get().encode()).hexdigest());count+=1
  b.close()
 a=np.array(Image.open(D/'runtime_blank.png'));c=np.array(Image.open(D/'runtime_full.png'));diff=np.any(a!=c,axis=2);diff[20:224,420:596]=False;assert not diff.any();assert not errors;assert len(unique)==count
 report={'validToggleCombinations':count,'uniqueCanvasHashes':len(unique),'pageErrors':errors,'changedOutsideFace':int(diff.sum()),'method':'Chromium canvas, real PNG inputs; 1 eye family only; toggle tests not cross-fit acceptance'};(D/'browser_report.json').write_text(json.dumps(report,indent=2));print(report)
if __name__=='__main__':run()
