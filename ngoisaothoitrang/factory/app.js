'use strict';
const $=id=>document.getElementById(id), canvas=document.querySelector('canvas');
const ctx=canvas.getContext('2d'), stage=$('stage');
let cfg, rows=[], index=0, library=[], selected=new Set(), view='base', zoom='fit', seq=0;
const row=()=>rows[index], val=id=>$(id).value, csv=id=>val(id).split(',').map(x=>x.trim()).filter(Boolean);
const ref=()=>cfg.contract.references.find(r=>r.id===cfg.contract.slots[val('slot')][0]);
const roles=()=>Object.keys(cfg.roles[val('slot')]||{main:1});
function options(id,values){$(id).replaceChildren(...values.map(s=>new Option(s,s)))}
function status(s,error=false){$('message').textContent=s;$('message').classList.toggle('error',error)}
function fail(e){status(e.message,true)}
function action(id,fn){$(id).onclick=async()=>{try{await fn()}catch(e){fail(e)}}}
async function api(path,d,binary=false){
  const r=await fetch('/'+path,d?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}:{});
  if(!r.ok)throw Error((await r.json()).error);
  return binary?r.blob():r.json()
}
function bytes(file){
  return new Promise((ok,no)=>{
    const reader=new FileReader();
    reader.onload=()=>ok(reader.result.split(',')[1]);reader.onerror=no;reader.readAsDataURL(file)
  })
}
async function download(path,d,name){
  const blob=await api(path,d,true),a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
  status('Đã tạo '+name)
}
function fresh(i){return {role:roles()[i]||roles()[0],mode:'registered_crop',pins:{},floor:0,tolerance:24,opacity:100}}
function pinMenu(){
  const before=val('anchor');
  $('anchor').replaceChildren(...ref().anchors.map(k=>new Option((row().pins[k]?'✓ ':'')+k,k)));
  if(ref().anchors.includes(before))$('anchor').value=before;
  $('pins').hidden=!['mesh','registered_crop'].includes(val('mode'))
}
const fields=['role','mode','refine','floor','opacity','tolerance','hide','key','tint'];
function selectLayer(i){
  index=i;options('layers',rows.map((r,j)=>(j+1)+' · '+r.role));$('layers').selectedIndex=i;
  options('role',roles());
  for(const id of fields)$(id).value=row()[id]??'';
  for(const id of ['confirmed','green'])$(id).checked=!!row()[id];
  for(const id of ['raw','matte','clip','trimap']){
    $(id).value='';$(id).previousElementSibling?.remove();
    const tag=document.createElement('small');tag.textContent=row()[id]?' ✓ '+(row()[id].name||'PNG'):'';
    $(id).before(tag)
  }
  $('shoe').hidden=val('slot')!=='shoes';pinMenu();
}
function setZoom(){
  const factor=zoom==='fit'?Math.min((stage.clientWidth-3)/canvas.width,(stage.clientHeight-3)/canvas.height):zoom;
  canvas.style.width=canvas.width*factor+'px';
  $('zoom').selectedIndex=['100%','200%','400%','800%'].indexOf(Math.round(factor*100)+'%');
  $('info').textContent=ref().id+' · '+Math.round(factor*100)+'%'
}
async function draw(next=view){
  view=next;
  const token=++seq;
  for(const id of ['source','wear','base'])$(id).classList.toggle('active',id===view);
  ctx.clearRect(0,0,canvas.width,canvas.height);
  let blob;
  if(view==='source'){
    blob=row().raw;
    if(!blob){status('Chọn ảnh PNG cho lớp này.');return}
  }else if(view==='base')blob=await api('body.png',null,true);
  else blob=await api('preview',{keys:[...selected]},true);
  const img=await createImageBitmap(blob);
  if(token!==seq){img.close();return}
  canvas.width=img.width;canvas.height=img.height;ctx.drawImage(img,0,0);img.close();
  if(view==='source'){
    const pins=Object.entries(row().pins);
    for(const [name,[x,y]] of pins){
      ctx.fillStyle='#ad245b';ctx.strokeStyle='white';ctx.lineWidth=2;
      ctx.beginPath();ctx.arc(x,y,Math.max(4,canvas.width*.008),0,Math.PI*2);ctx.fill();ctx.stroke();
      ctx.font='bold '+Math.max(12,canvas.width*.018)+'px sans-serif';
      ctx.strokeText(name,x+8,y-8);ctx.fillText(name,x+8,y-8)
    }
  }
  setZoom();
  status(view==='source'?'Ảnh nguồn · Chạm để đặt mốc.':view==='wear'?'Tổ hợp hợp lệ · '+selected.size+' món · Chưa duyệt mỹ thuật':'Master Body · chỉ đọc')
}
function recipe(){
  const files={},layers=rows.map((r,i)=>{
    if(!r.raw)throw Error('Thiếu PNG lớp '+(i+1));
    let placement={mode:r.mode};
    if(['mesh','registered_crop'].includes(r.mode))Object.assign(placement,{sourceAnchors:r.pins,anchorsConfirmed:!!r.confirmed});
    const l={id:'part'+(i+1),role:r.role,refine:r.refine||'',placement,floor:+r.floor,tolerance:+r.tolerance,opacity:+r.opacity/100,
      tint:r.tint||null,key:r.key||null,greenMaterialReviewed:!!r.green,hide:(r.hide||'').split(',').map(v=>v.trim()).filter(Boolean)};
    for(const k of ['raw','matte','clip','trimap'])if(r[k]){
      const filename=k+i+'.png';files[filename]=r[k];l[k==='raw'?'file':k]=filename
    }
    return l
  });
  const d={id:val('name'),slot:val('slot'),material:val('material'),layers,origin:val('origin'),fitFamily:val('family'),
    conflicts:csv('conflicts'),requires:csv('requires')};
  if(d.slot==='shoes'&&$('flat').checked)d.footProfile=cfg.contract.footProfile;
  return {d,files}
}
async function compile(d,files){
  const data={};
  for(const l of d.layers)for(const key of ['file','matte','clip','trimap'])if(l[key]){
    if(!files[l[key]])throw Error('Thiếu '+l[key]);
    data[l[key]]=await bytes(files[l[key]])
  }
  return (await api('compile',{recipe:d,files:data})).key
}
async function refresh(){
  library=await api('library');
  $('count').textContent=library.length+' phiên bản · Đã chọn '+selected.size;
  $('library').replaceChildren();
  for(const {key,item} of library){
    const label=document.createElement('label'),input=document.createElement('input');
    input.type='checkbox';input.checked=selected.has(key);
    input.onchange=async()=>{
      input.checked?selected.add(key):selected.delete(key);
      $('count').textContent=library.length+' phiên bản · Đã chọn '+selected.size;
      try{await draw('wear')}catch(e){fail(e)}
    };
    label.append(input,item.id+' · '+key.slice(-6),document.createElement('br'),item.slot+' / '+item.layers.length+' lớp');
    $('library').append(label)
  }
}
async function make(){
  status('Đang biên dịch…');
  const {d,files}=recipe(),key=await compile(d,files);
  for(const other of library)if(other.item.slot===d.slot)selected.delete(other.key);
  selected.add(key);await refresh();await draw('wear')
}
async function sample(){
  const d=cfg.sample;
  $('slot').value=d.slot;$('name').value=d.id;$('origin').value=d.origin;$('material').value=d.material;
  for(const k of ['family','requires','conflicts'])$(k).value='';
  const raw=await api('sample.png',null,true);
  rows=[{...fresh(0),raw,floor:d.layers[0].floor,confirmed:true,pins:structuredClone(d.layers[0].placement.sourceAnchors)}];
  selectLayer(0);selected.clear();await make();focusRef()
}
function focusRef(){
  if(view==='source'){zoom='fit';setZoom();return}
  const [x,y,r,b]=ref().box;
  zoom=Math.min(8,stage.clientWidth/(r-x),stage.clientHeight/(b-y));
  setZoom();stage.scrollLeft=(x+r)*zoom/2-stage.clientWidth/2;stage.scrollTop=(y+b)*zoom/2-stage.clientHeight/2
}
async function init(){
  cfg=await api('config');options('slot',Object.keys(cfg.contract.slots));
  $('slot').value='earrings';rows=[fresh(0)];selectLayer(0);
  $('slot').onchange=()=>{rows=[fresh(0)];$('flat').checked=false;selectLayer(0);zoom='fit';draw('base').catch(fail)};
  $('layers').onchange=()=>{selectLayer($('layers').selectedIndex);draw('source').catch(fail)};
  for(const id of fields)$(id).oninput=()=>{
    row()[id]=val(id);
    if(id==='role')$('layers').options[index].text=(index+1)+' · '+val(id);
    if(id==='mode')pinMenu()
  };
  for(const id of ['confirmed','green'])$(id).onchange=()=>row()[id]=$(id).checked;
  for(const id of ['raw','matte','clip','trimap'])$(id).onchange=()=>{
    row()[id]=$(id).files[0];
    if(id==='raw'){row().pins={};row().confirmed=false;zoom='fit'}
    selectLayer(index);draw('source').catch(fail)
  };
  canvas.onclick=e=>{
    if(view!=='source'||!row().raw||$('pins').hidden)return;
    const b=canvas.getBoundingClientRect();
    row().pins[val('anchor')]=[Math.floor((e.clientX-b.left)*canvas.width/b.width),Math.floor((e.clientY-b.top)*canvas.height/b.height)];
    row().confirmed=$('confirmed').checked=false;pinMenu();
    $('anchor').value=ref().anchors.find(k=>!row().pins[k])||val('anchor');draw().catch(fail)
  };
  action('reset',()=>{row().pins={};row().confirmed=$('confirmed').checked=false;pinMenu();return draw('source')});
  action('add',()=>{if(rows.length<8){rows.push(fresh(rows.length));selectLayer(rows.length-1);return draw('source')}});
  action('remove',()=>{rows.splice(index,1);if(!rows.length)rows.push(fresh(0));selectLayer(0);return draw('source')});
  for(const id of ['source','base','wear'])action(id,()=>{zoom='fit';return draw(id)});
  action('focus',focusRef);action('full',()=>{zoom='fit';setZoom()});
  $('zoom').onchange=()=>{zoom=parseInt(val('zoom'))/100;setZoom()};
  $('bg').onchange=()=>stage.className=val('bg');
  for(const look of ['sapphire','amber','cross'])action(look,async()=>{
    status('Đang xử lý các lớp R2… Lần đầu có thể mất 10–30 giây.');
    const presets=await api('r2',{});
    selected=new Set(presets[look]);zoom='fit';
    $('report').textContent='';
    await refresh();await draw('wear')
  });
  action('sample',sample);action('compile',make);
  action('clear',async()=>{selected.clear();await refresh();await draw('wear')});
  action('qa',async()=>{
    if(!selected.size)throw Error('Chọn món trong kho');
    const q=await api('qa',{keys:[...selected]});
    const names={'slot conflict':'Xung đột danh mục','eye family mismatch':'Sai họ mắt','required item missing':'Thiếu món đi kèm','item conflict':'Xung đột món'};
    const lines=['Đạt '+(q.counts.pass||0)+' / '+q.tested+' tổ hợp'+(q.truncated?' · Đã giới hạn':'')];
    for(const [reason,total] of Object.entries(q.counts))if(reason!=='pass'){
      lines.push((names[reason]||reason)+' × '+total+' · '+q.examples[reason].join(', '))
    }
    $('report').textContent=lines.join('\n');
    status('Đã kiểm tra quy tắc tương thích.')
  });
  action('export',()=>download('export',{keys:[...selected]},'candidates.zip'));
  action('reference',()=>download('reference',{slot:val('slot'),brief:val('brief')},ref().id+'.zip'));
  action('run',async()=>{
    const files=Object.fromEntries([...$('batch').files].map(f=>[f.name,f]));
    $('report').textContent='';
    for(const f of Object.values(files).filter(f=>f.name.endsWith('.json'))){
      try{const d=JSON.parse(await f.text());const key=await compile(d.recipe||d,files);
        selected.add(key);$('report').textContent+=key+' ✓\n'
      }catch(e){$('report').textContent+=f.name+' · '+e.message+'\n'}
    }
    await refresh();status('Đã xử lý lô. Xem kết quả từng món.')
  });
  new ResizeObserver(setZoom).observe(stage);
  await refresh();await draw('base');
  document.body.dataset.ready='true'
}
init().catch(fail);
