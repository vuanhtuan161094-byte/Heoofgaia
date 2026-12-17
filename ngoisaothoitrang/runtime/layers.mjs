// Original minimal paper-doll ordering contract. No game logic or external dependencies.
export function resolveLayers(items, {bodyVersion,pose,conflicts=[]}) {
 const slots=new Set(), ids=new Set();
 for(const i of items){
  if(!i.id||ids.has(i.id)) throw Error('duplicate or missing item ID'); ids.add(i.id);
  if(!i.slot||slots.has(i.slot)) throw Error('duplicate or missing slot'); slots.add(i.slot);
  if(i.bodyVersion!==bodyVersion||i.pose!==pose) throw Error('incompatible body or pose');
  if(!Array.isArray(i.layers)||!i.layers.length) throw Error('missing item layers');
 }
 for(const [a,b] of conflicts) if(slots.has(a)&&slots.has(b)) throw Error('slot conflict: '+a+' '+b);
 const layers=items.flatMap(i=>i.layers.map(l=>({...l,key:i.id+'/'+l.id})));
 const keys=new Set();for(const l of layers){if(!l.id||!l.file||!Number.isInteger(l.z)||keys.has(l.key)) throw Error('invalid layer');keys.add(l.key);}
 return layers.sort((a,b)=>a.z-b.z||(a.key<b.key?-1:a.key>b.key?1:0));
}
export async function drawLayers(canvas,layers){
 const ctx=canvas.getContext('2d');const imgs=await Promise.all(layers.map(l=>new Promise((ok,fail)=>{const im=new Image();im.onload=()=>ok(im);im.onerror=fail;im.src=l.file;})));
 for(const im of imgs)if(im.naturalWidth!==canvas.width||im.naturalHeight!==canvas.height)throw Error('canvas mismatch');
 ctx.clearRect(0,0,canvas.width,canvas.height);for(const im of imgs)ctx.drawImage(im,0,0);
}
