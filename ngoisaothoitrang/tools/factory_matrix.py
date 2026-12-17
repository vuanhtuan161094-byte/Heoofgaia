"""Audit the saved atlas, not the source drawings, for 32 actual R2 outfits."""
import json, itertools, hashlib
from PIL import Image
from factory_core import BODY, SIZE, sha, save, compatible, validate_item, compose, require


def render_matrix(out):
    root=out/'pack'
    atlas=root/'atlas'
    index=json.loads((atlas/'atlas.json').read_text())
    pages=[]
    for entry in index['pages']:
        p=atlas/entry['file']
        require(sha(p)==entry['sha256'],'atlas checksum')
        pages.append(Image.open(p).convert('RGBA'))
    catalog={p.name:validate_item(p) for p in (root/'items').iterdir()}
    images={}
    for sprite in index['sprites']:
        x,y,w,h=sprite['rect']
        tile=pages[sprite['page']].crop((x,y,x+w,y+h))
        name,layer=sprite['key'].split('/')
        info=next(l for l in catalog[name]['layers'] if l['id']==layer)
        raw=Image.open(root/'items'/name/info['file'])
        l,t=sprite['offset']
        require(tile.tobytes()==raw.crop((l,t,l+w,t+h)).tobytes(),'sprite mismatch')
        images[name,layer]=tile,(l,t)
    def render(ids):
        compatible([catalog[k] for k in ids])
        stack=[(20,'body','base',Image.open(BODY).convert('RGBA'),(0,0))]
        for name in ids:
            for layer in catalog[name]['layers']:
                stack.append((layer['z'],catalog[name]['slot'],layer['id'],*images[name,layer['id']]))
        im=Image.new('RGBA',SIZE)
        for _,_,_,tile,xy in sorted(stack,key=lambda row:row[:3]):
            im.alpha_composite(tile,xy)
        return im
    for key,ids in json.loads((out/'looks.json').read_text()).items():
        require(Image.open(out/(key+'.png')).tobytes()==render(ids).tobytes(),'atlas render mismatch')
    results=[]
    sheet=Image.new('RGB',(8*264,4*392),'#e7dcda')
    for i,(eye,lip,dress,coat,jewels) in enumerate(itertools.product(
            ['face','amber'],['face','amber'],['rosalie','nocturne'],[False,True],[False,True])):
        ids=['espresso',dress,'ballet',lip+'_lips',lip+'_brows',eye+'_nose',eye+'_eyes',eye+'_iris',eye+'_lashes']
        if coat:ids.append('aurelia')
        if jewels:ids.append('sapphire_01')
        im=render(ids)
        results.append(dict(index=i,ids=ids,rgbaSha256=hashlib.sha256(im.tobytes()).hexdigest()))
        tile=Image.new('RGB',(256,384),'#fffaf5')
        thumb=im.resize(tile.size,Image.Resampling.LANCZOS)
        tile.paste(thumb,mask=thumb.getchannel('A'))
        sheet.paste(tile,(i%8*264+4,i//8*392+4))
    require(len({item['rgbaSha256'] for item in results})==32,'no visible change')
    save(out/'matrix.json',results)
    sheet.save(out/'matrix.png')
    return len(results)
