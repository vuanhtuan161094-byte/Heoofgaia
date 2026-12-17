"""Validate compiled candidates and declared compatibility; no art approval."""
import json
from pathlib import Path
from PIL import Image
from reference_builder import load_contract,sha
from asset_compiler import require,ident,ROLES,safe
def validate_item(folder):
    folder=Path(folder);d=json.loads((folder/'item.json').read_text());c=load_contract()
    ident(d['id']);require(d['schemaVersion']==2 and d['status']=='candidate','invalid gate')
    require(d['bodyVersion']==c['bodyVersion'] and d['pose']==c['pose'] and d['bodySha256']==c['bodySha256'] and d['canvas']==c['canvas'],'identity mismatch')
    require(d['slot'] in c['slots'],'unknown slot');ref,z=c['slots'][d['slot']]
    require(d['reference']==ref,'reference mismatch')
    r=next(x for x in c['references'] if x['id']==ref);x,y,x1,y1=r['box']
    ids=set()
    require(bool(d['layers']),'no layers')
    for l in d['layers']:
        ident(l['id']);require(l['id'] not in ids,'duplicate layer');ids.add(l['id'])
        roles=ROLES.get(d['slot'],{'main':z});require(roles.get(l['role'])==l['z'],'invalid z')
        p=safe(folder,l['file']);require(sha(p)==l['sha256'],'asset hash mismatch')
        im=Image.open(p);require(im.format=='PNG' and im.mode=='RGBA' and list(im.size)==c['canvas'],'invalid PNG')
        b=im.getchannel('A').getbbox();require(b and list(b)==l['bbox'] and x<=b[0]<b[2]<=x1 and y<=b[1]<b[3]<=y1,'invalid bounds')
        if d['slot']=='iris':require(bool(l.get('clipMaskSha256')),'iris mask missing')
    return d
def compatible(items):
    c=load_contract();slots={};ids=set()
    for i in items:
        require(i['id'] not in ids and i['slot'] not in slots,'duplicate item/slot')
        require(i['bodyVersion']==c['bodyVersion'] and i['pose']==c['pose'] and i['bodySha256']==c['bodySha256'],'incompatible body')
        ids.add(i['id']);slots[i['slot']]=i
        if i['slot']=='shoes':require(i.get('footProfile')==c['footProfile'],'foot mismatch')
    for a,b in c['conflicts']:require(not(a in slots and b in slots),'slot conflict')
    for i in items:
        require(not(set(i.get('conflicts',[]))&ids),'item conflict')
        require(set(i.get('requires',[]))<=ids,'required item missing')
    for s in ('iris','lashes','eyeliner','eyeshadow'):
        if s in slots: require('eyes' in slots and slots[s].get('fitFamily')==slots['eyes'].get('fitFamily') and bool(slots[s].get('fitFamily')),'eye family mismatch')
    return True
