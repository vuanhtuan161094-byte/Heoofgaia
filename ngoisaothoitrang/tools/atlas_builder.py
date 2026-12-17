"""Deterministic trimmed atlas with exact origin restoration, no rotation."""
import json
from pathlib import Path
from PIL import Image
from asset_validator import validate_item
from asset_compiler import require
from reference_builder import sha
def pack(folders,out,limit=2048,gutter=2):
    require(limit>=32 and gutter>=2,'invalid atlas config');out=Path(out);out.mkdir(parents=True,exist_ok=False)
    files=[];records=[];page=None;x=y=row=0;keys=set()
    def flush(p):
        name='atlas-%02d.png'%len(files)
        p.save(out/name)
        files.append({'file':name,'sha256':sha(out/name)})
    for folder in sorted(map(Path,folders),key=lambda p:str(p)):
        d=validate_item(folder)
        for l in sorted(d['layers'],key=lambda l:l['id']):
            key=d['id']+'/'+l['id'];require(key not in keys,'duplicate atlas key');keys.add(key)
            im=Image.open(folder/l['file']);b=tuple(l['bbox']);crop=im.crop(b);w,h=crop.size
            require(w+2*gutter<=limit and h+2*gutter<=limit,'oversized sprite')
            if page is None:
                page=Image.new('RGBA',(limit,limit));x=y=row=0
            if x+w+2*gutter>limit:x=0;y+=row;row=0
            if y+h+2*gutter>limit:
                flush(page)
                page=Image.new('RGBA',(limit,limit));x=y=row=0
            px,py=x+gutter,y+gutter;page.paste(crop,(px,py))
            require(page.crop((px,py,px+w,py+h)).tobytes()==crop.tobytes(),'atlas roundtrip mismatch')
            records.append({'key':key,'page':len(files),'rect':[px,py,w,h],'offset':[b[0],b[1]],'canvas':d['canvas'],'sha256':l['sha256']})
            x+=w+2*gutter;row=max(row,h+2*gutter)
    require(bool(records),'empty atlas')
    flush(page)
    m={'pages':files,'sprites':records,'gutter':gutter,'rotation':False}
    (out/'atlas.json').write_text(json.dumps(m,indent=2));return m
