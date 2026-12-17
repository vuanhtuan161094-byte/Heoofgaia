"""Rebuild the two R2 looks from original source sheets and reviewed landmarks."""
import json, tempfile
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import numpy as np
from factory_core import SIZE, ROOT, MASTER, SAMPLE, C, sha, produce, compose, export, save, validate_item
from factory_matte import refine

SRC=ROOT/'factory/r2'
LANCZOS=Image.Resampling.LANCZOS


def canvas():
    return Image.new('RGBA',SIZE)


def fit(im,box,out=None):
    if out is None: out=canvas()
    l,t,r,b=box
    out.alpha_composite(im.resize((r-l,b-t),LANCZOS),(l,t))
    return out


def alpha(im,a):
    result=im.copy()
    result.putalpha(Image.fromarray(np.clip(a,0,255).astype('uint8')))
    return result


def face_parts(im,amber):
    # Source landmarks measured in the original 1536 x 1024 sheets.
    brow=fit(im.crop((80,140 if amber else 60,1456,263 if amber else 226)),
             (455,92,561,100 if amber else 102))
    nose=im.crop((298,744 if amber else 710,508,885 if amber else 972))
    nose=fit(nose,(500,142 if amber else 132,516,153))
    lips=fit(im.crop((762,682,1308,917) if amber else (795,735,1318,966)),
             (493,165,523,178) if amber else (494,166,522,178))
    # Sclera interiors and covered iris arcs are reconstructions, not recovered data.
    curve=([(261,455),(332,449),(405,439),(455,442),(520,454),(584,485),(629,526),
            (581,517),(492,521),(418,523),(341,511),(287,484)] if amber else
           [(269,482),(319,453),(366,435),(421,426),(476,428),(535,452),(581,486),
            (633,544),(588,534),(527,535),(464,545),(401,544),(352,533),(298,507)])
    opening=Image.new('L',im.size)
    ImageDraw.Draw(opening).polygon(curve,255)
    opening=ImageChops.lighter(opening,opening.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
    crop=(60,310,1476,620)
    box=(445,100,571,131) if amber else (444,98,572,133)
    def eyes(src):
        return fit(src.crop(crop),box)
    ap=opening.crop(crop).resize((box[2]-box[0],box[3]-box[1]),LANCZOS)
    mask=Image.new('L',SIZE)
    mask.paste(ap,box[:2])
    sclera=Image.new('RGBA',SIZE,(255,248,246,0))
    sclera.putalpha(mask)
    # Explicit liner/lash class separated from crease/tear line by ink density.
    strip=im.crop(crop)
    rgb=np.asarray(strip).astype('f')
    outer=rgb[:,:,3]*(1-np.asarray(opening.crop(crop))/255.)
    ink=np.clip((155-rgb[:,:,:3].mean(2))/50,0,1)
    lashes=fit(alpha(strip,outer*ink),box)
    lid=fit(alpha(strip,outer*(1-ink)),box)
    iris=canvas()
    radius=82 if amber else 96
    for cx,dx in zip(([447,1090] if amber else [438,1098]),(478,538)):
        cy=452 if amber else 462
        y,x=np.mgrid[-radius:radius,-radius:radius]
        # Mirror the visible lower sector into the hidden cap.
        sy=np.where(y<(-6 if amber else -25),-y,y)
        sy=np.minimum(sy,(65 if amber else 81))
        patch=np.array(im)[cy+sy,cx+x]
        patch[:,:,3]=np.clip((radius-np.hypot(x,y))*255,0,255)
        fit(Image.fromarray(patch),(dx-8,108,dx+8,124) if amber else (dx-9,107,dx+9,125),iris)
    # Soft blush is a procedural makeup layer, independent of the base skin.
    gy,gx=np.mgrid[:58,:124]
    blush=Image.new('RGBA',(124,58),(240,95,106,0))
    blush=alpha(blush,55*np.exp(-((abs(gx-62)-38)/16)**2-((gy-28)/8)**2))
    return dict(brows={'main':brow},nose={'main':nose},lips={'main':lips},
                eyes={'sclera':sclera,'lid':lid},iris={'main':iris},
                lashes={'main':lashes},blush={'main':fit(blush,(446,110,570,168))}),mask


def hair_parts(im):
    front=im.crop((710,50,1210,758))
    # Part the two side locks a little further at eye height.
    grid=[]
    for y in range(0,280,4):
        for x in range(0,216,4):
            def pt(a,b):
                delta=a-108
                return (250+delta*(2.45-.82*np.exp(-((b-105)/45)**2)*np.exp(-(delta/71)**2)),b*708/280)
            grid.append(((3*x,3*y,3*x+12,3*y+12),sum((pt(a,b) for a,b in [(x,y),(x,y+4),(x+4,y+4),(x+4,y)]),())))
    bangs=front.transform((648,840),Image.Transform.MESH,grid,Image.Resampling.BICUBIC)
    return dict(back=fit(im.crop((10,35,700,1254)),(303,6,713,665)),
                front=fit(bangs,(400,7,616,287)))


def shoe_pair(im):
    shoes=canvas()
    for x,box in [(90,(367,1332,477,1519)),(625,(480,1332,579,1519))]:
        fit(im.crop((x,0,x+535,1254)),box,shoes)
    # Tighten straps around the ankles without shrinking the toe boxes.
    fitted=canvas()
    for x0,x1,c,offset in [(367,477,422,4),(480,579,524,0)]:
        mesh=[]
        def ends(y):
            k=np.interp(y,[1332,1360,1380,1440,1465,1519],[.77,.79,.84,.87,.97,1])
            return (c+offset+(x0-c)/k,y,c+offset+(x1-c)/k,y)
        for y in range(1332,1519):
            a,b=ends(y),ends(y+1)
            mesh.append(((x0,y,x1,y+1),a[:2]+b[:2]+b[2:]+a[2:]))
        isolated=canvas()
        isolated.paste(shoes.crop((x0,1332,x1,1519)),(x0,1332))
        fitted.alpha_composite(isolated.transform(SIZE,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC))
    return fitted


def dress_part(im,rose=False):
    # (source row, target row, scale). Adjacent strips share both boundary vertices.
    knots=([(99,218,.71),(310,357,.69),(480,472,.71),(575,546,.73),(1460,1060,.80)]
           if rose else [(232,234,1),(500,488,1.04),(850,827,.91),(1320,1278,.84)])
    rows,ys,scales=zip(*knots)
    q=[]
    for y in range(ys[0],ys[-1]):
        a,b=np.interp([y,y+1],ys,rows)
        u,v=432/np.interp([y,y+1],ys,scales)
        q.append(((80,y,944,y+1),(512-u,a,512-v,b,512+v,b,512+u,a)))
    result=im.transform(SIZE,Image.Transform.MESH,q,Image.Resampling.BICUBIC)
    # Limit hand cutouts to the outer contour; legacy zones also include hip pixels.
    bounds=[(490,410,596),(540,394,612),(565,384,625),(590,374,633),
            (640,355,653),(690,347,663),(760,351,657),(826,362,646)]
    rows,left,right=zip(*bounds)
    y,x=np.mgrid[0:1536,0:1024]
    arms=(y>=490)&(y<826)&((x<np.interp(y,rows,left))|(x>np.interp(y,rows,right)))
    skin=np.array(Image.open(MASTER/'master_body.png').getchannel('A'))
    cutout=Image.fromarray(np.where(arms,skin,0).astype('uint8'))
    result.putalpha(ImageChops.subtract(result.getchannel('A'),cutout))
    return result


def build_r2(library,out=None):
    sets={}
    raw=json.loads((SRC/'sources.json').read_text())
    for name,checksum in raw.items():
        if sha(SRC/(name+'.png'))!=checksum: raise ValueError('source changed: '+name)
    def source(name):
        return refine(Image.open(SRC/(name+'.png')),mode='edge')
    def item(name,slot,parts,source_name,family=None,mask=None,material='opaque'):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            d=dict(id=name,slot=slot,material=material,layers=[],origin=source_name,
                   originalSha256=raw[source_name],pipeline='R2.1')
            if family:d['fitFamily']=family
            if slot=='shoes':d['footProfile']=C['footProfile']
            for role,im in parts.items():
                im.save(base/(role+'.png'))
                layer=dict(file=role+'.png',role=role,id=role,placement={'mode':'master'})
                if mask is not None:
                    mask.save(base/'opening.png')
                    layer['clip']='opening.png'
                d['layers'].append(layer)
            sets[name]=produce(d,base,library)
    faces=[]
    for variant in ['face','amber']:
        parts,mask=face_parts(source(variant),variant=='amber')
        ids=[]
        for slot,layers in parts.items():
            if slot=='blush' and variant=='amber':continue
            name=variant+'_'+slot
            item(name,slot,layers,variant,variant if slot in ('eyes','iris','lashes') else None,
                 mask if slot=='iris' else None)
            ids.append(name)
        faces.append(ids)
    item('espresso','hair',hair_parts(source('hair')),'hair')
    item('nocturne','dress',{'front':dress_part(source('dress'))},'dress')
    item('rosalie','dress',{'front':dress_part(source('rose'),True)},'rose')
    item('ballet','shoes',{'main':shoe_pair(source('shoes'))},'shoes')
    coat=refine(Image.open(SRC/'coat.png'),mode='voile')
    front=fit(coat.crop((78,142,946,1196)),(150,217,866,1022))
    item('aurelia','coat',{'front':front},'coat',material='sheer')
    sets['sapphire_01']=produce(json.loads(SAMPLE.read_text()),SAMPLE.parent,library)
    core=['espresso','nocturne','ballet','sapphire_01']
    looks={'sapphire':faces[0]+core+['aurelia'],'amber':faces[1]+['espresso','rosalie','ballet'],
           'cross':[k for k in faces[0] if k not in ('face_lips','face_brows')]+['amber_lips','amber_brows']+core}
    if out:
        out.mkdir(parents=True,exist_ok=True)
        save(out/'looks.json',looks)
        for key,ids in looks.items():
            compose([sets[n] for n in ids]).save(out/(key+'.png'))
    return dict(paths=sets,looks=looks)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'build/r2')
    parser.add_argument('--export',action='store_true')
    args=parser.parse_args()
    result=build_r2(ROOT/'build/factory/library',args.out)
    if args.export:export(list(result['paths'].values()),args.out/'pack')
    print(len(result['paths']),'candidates')
