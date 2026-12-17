"""Factory authoring stage. V2 remains the only canonical compiler."""
import json, hashlib, tempfile, itertools, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageColor
from reference_builder import MASTER, ROOT, sha, load_contract
from asset_compiler import ident, require, safe, compile_asset, ROLES
from asset_validator import validate_item, compatible
from atlas_builder import pack

C = load_contract()
ANCHORS = json.loads((MASTER/'manifest.json').read_text())['anchors']
REF = {r['id']:r for r in C['references']}
SIZE = tuple(C['canvas'])
BODY = MASTER/'master_body.png'
SAMPLE = ROOT/'factory/sample/sapphire.json'
VERSION = 'factory-1.1'


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))


def read_png(path):
    with Image.open(path) as im:
        require(im.format == 'PNG' and im.width*im.height <= 16000000, 'PNG only, max 16 MP')
        return im.convert('RGBA')


def prepare(im, layer, material, matte):
    """Optional source-space matte, chroma unmix and luminance-preserving tint."""
    if matte:
        with Image.open(matte) as mask:
            require(mask.mode == 'L' and mask.size == im.size, 'source matte must be matching grayscale')
            im.putalpha(ImageChops.multiply(im.getchannel('A'),mask))
    key = layer.get('key')
    tint = layer.get('tint')
    opacity = float(layer.get('opacity',1))
    floor = int(layer.get('floor',0))
    require(0 < opacity <= 1 and 0 <= floor <= 254, 'bad opacity or alpha floor')
    if key:
        require(material=='opaque', 'use a reviewed alpha matte for sheer/effect')
        bg = np.array(ImageColor.getrgb(key), np.float32)
        tolerance = float(layer.get('tolerance',24))
        require(0 <= tolerance <= 220, 'key tolerance')
    if tint:
        dye = np.array(ImageColor.getrgb(tint), np.float32)/255
    # Bound float workspace even for large authoring exports.
    for y in range(0,im.height,128):
        strip = np.asarray(im.crop((0,y,im.width,min(y+128,im.height))),np.float32)
        rgb, a = strip[:,:,:3],strip[:,:,3:]
        if key:
            f = np.clip((np.max(abs(rgb-bg),axis=2,keepdims=True)-tolerance)/32,0,1)
            rgb[:] = (rgb-bg*(1-f))/np.maximum(f,.01)
            a *= f
        if tint:
            lum = np.clip(rgb,0,255) @ np.array([.2126,.7152,.0722],np.float32)
            v = lum[:,:,None]/255
            rgb[:] = 255*(2*np.minimum(v,1-v)*dye + np.maximum(0,2*v-1))
        a[:] = np.where(a<=floor,0,a*opacity)
        rgb[a[:,:,0]<.5] = 0
        im.paste(Image.fromarray(strip.clip(0,255).round().astype('uint8')),(0,y))
    return im


def mesh(im, placement, ref):
    """Inverse thin-plate spline sampled on a regular mesh, fail on folds or clipping."""
    src = placement['sourceAnchors']
    require(placement.get('anchorsConfirmed') is True and len(src)>=3 and
            set(src)<=set(ref['anchors']), 'confirm 3+ non-collinear anchors')
    s = np.array(list(src.values()),float)
    t = np.array([ANCHORS[k] for k in src],float)
    require(s.shape==t.shape and ((s>=0)&(s<im.size)).all(), 'source landmarks')
    def basis(points):
        d = ((points[:,None,:]-t)**2).sum(2)
        return np.c_[d*np.log(d+1e-12),np.ones(len(points)),points]
    b = basis(t)
    mat = np.block([[b],[np.c_[b[:,-3:].T,np.zeros((3,3))]]])
    require(np.linalg.matrix_rank(mat)==len(mat),'degenerate target')
    coef = np.linalg.solve(mat,np.vstack((s,np.zeros((3,2)))))
    # Include each target in grid for exact landmark interpolation.
    x0,y0,x1,y1 = ref['box']
    xs = sorted(set(range(x0,x1,16))|{x1}|set(t[:,0].astype(int).tolist()))
    ys = sorted(set(range(y0,y1,16))|{y1}|set(t[:,1].astype(int).tolist()))
    grid = (basis(np.array([(x,y) for y in ys for x in xs]))@coef).reshape(len(ys),len(xs),2)
    quads = []
    for j,y in enumerate(ys[:-1]):
        for i,x in enumerate(xs[:-1]):
            q = grid[[j,j+1,j+1,j],[i,i,i+1,i+1]]
            e = np.roll(q,-1,axis=0)-q
            cross = e[:,0]*np.roll(e[:,1],-1)-e[:,1]*np.roll(e[:,0],-1)
            require((cross<-.001).all(),'folded mesh')
            quads.append(((x,y,xs[i+1],ys[j+1]),tuple(q.ravel())))
    # Reject any nontransparent source pixel beyond mapped perimeter.
    from PIL import ImageDraw
    inside = Image.new('L',im.size)
    edge = np.concatenate([grid[0],grid[1:,-1],grid[-1,-2::-1],grid[-2:0:-1,0]])
    ImageDraw.Draw(inside).polygon([tuple(v) for v in edge],255)
    require(not ImageChops.subtract(im.getchannel('A'),inside).getbbox(),'mesh clips artwork')
    return im.transform(SIZE,Image.Transform.MESH,quads,Image.Resampling.BICUBIC)


def recipe_files(d):
    for layer in d['layers']:
        for key in ('file','matte','clip','trimap'):
            if layer.get(key):
                yield layer[key]


def produce(d, base, library):
    require(sha(BODY)==C['bodySha256'],'master changed')
    slot, name = d['slot'], ident(d['id'])
    ref = REF[C['slots'][slot][0]]
    require(1<=len(d['layers'])<=8,'1–8 layers')
    for field in ('requires','conflicts'):
        for other in d.get(field,[]): ident(other)
    source = {p:sha(safe(base,p)) for p in recipe_files(d)}
    record = dict(recipe=d, sources=source, body=C['bodySha256'], version=VERSION)
    # Keep original input bytes to replay a revision, including matte and clip masks.
    for filename in source:
        require(Path(filename).name==filename and filename.lower().endswith('.png'), 'flat PNG names required')
    digest = hashlib.sha256(json.dumps(record,sort_keys=True,allow_nan=False).encode()).hexdigest()
    dest = library/(name+'-'+digest[:16])
    if dest.exists():
        require(json.loads((dest/'recipe.json').read_text())==record,'cache mismatch')
        for filename,value in source.items():
            require(sha(dest/'inputs'/filename)==value,'cached input changed')
        validate_item(dest)
        return dest
    library.mkdir(parents=True,exist_ok=True)
    spec = {k:C[k] for k in ('bodyVersion','bodySha256','pose')}
    spec.update(id=name,slot=slot,reference=ref['id'],material=d['material'],layers=[])
    for k in ('fitFamily','footProfile','requires','conflicts'):
        if d.get(k): spec[k]=d[k]
    with tempfile.TemporaryDirectory(dir=library) as tmp:
        work=Path(tmp)
        for n,l in enumerate(d['layers']):
            require(l.get('expected',source[l['file']])==source[l['file']],'source changed')
            im=read_png(safe(base,l['file']))
            if l.get('refine'):
                from factory_matte import refine
                require(not l.get('key'),'choose either AI segmentation or key')
                if l.get('trimap'):
                    with Image.open(safe(base,l['trimap'])) as guide:
                        im=refine(im,guide,l['refine'])
                else:
                    im=refine(im,mode=l['refine'])
            im=prepare(im,l,d['material'],
                       safe(base,l['matte']) if l.get('matte') else None)
            pl=l['placement']
            if pl['mode']=='mesh':
                im=mesh(im,pl,ref)
                pl={'mode':'master'}
            p=work/f'layer{n}.png'
            im.save(p)
            a=dict(file=p.name,id=ident(l['id']),role=l['role'],placement=pl)
            if l.get('clip'):
                mask=safe(base,l['clip'])
                mp=work/f'mask{n}.png'
                shutil.copyfile(mask,mp)
                a['clipMask']=dict(file=mp.name,sha256=sha(mp))
            if l.get('greenMaterialReviewed') is True: a['greenMaterialReviewed']=True
            spec['layers'].append(a)
        save(work/'spec.json',spec)
        out=work/'result'
        compile_asset(work/'spec.json',out)
        validate_item(out)
        inputs=out/'inputs'
        inputs.mkdir()
        for filename,value in source.items():
            shutil.copyfile(safe(base,filename),inputs/filename)
            require(sha(inputs/filename)==value,'input changed during compile')
        save(inputs/'job.json',d)
        rules={}
        for l in d['layers']:
            if l.get('hide'):
                require(set(l['hide'])<=set(C['slots'])-{slot},'invalid occlusion targets')
                rules[l['id']]=l['hide']
        save(out/'occlusion.json',rules)
        save(out/'recipe.json',record)
        # Do not replace an existing candidate. Publishing is a single directory rename.
        out.rename(dest)
    return dest


def compose(folders):
    require(sha(BODY)==C['bodySha256'],'master changed')
    items=[validate_item(f) for f in folders]
    compatible(items)
    stack=[(20,'body','base',BODY,[])]
    for f,d in zip(folders,items):
        rules=json.loads((f/'occlusion.json').read_text())
        for l in d['layers']:
            stack.append((l['z'],d['slot'],l['id'],f/l['file'],rules.get(l['id'],[])))
    result=Image.new('RGBA',SIZE)
    stack.sort(key=lambda t:t[:3])
    for z,slot,lid,path,_ in stack:
        im=Image.open(path).convert('RGBA')
        for upper,_,_,mask,targets in stack:
            if upper>z and slot in targets:
                # Explicit hide is a cutout independent of visible material opacity.
                coverage=Image.open(mask).getchannel('A').point(lambda v:255 if v else 0)
                im.putalpha(ImageChops.subtract(im.getchannel('A'),coverage))
        result.alpha_composite(im)
    return result


def batch_qa(folders,limit=2048):
    require(folders,'empty selection')
    items=[validate_item(f) for f in folders]
    require(len({d['id'] for d in items})==len(items),'select one version per ID')
    counts={}
    examples={}
    tested=0
    # Singletons, pairs and the complete set. Structural QA only.
    for n in sorted({1,2,len(items)}):
        for group in itertools.combinations(items,n):
            if tested>=limit:
                return dict(tested=tested,counts=counts,examples=examples,truncated=True)
            result='pass'
            try: compatible(group)
            except ValueError as error: result=str(error)
            counts[result]=counts.get(result,0)+1
            examples.setdefault(result,[i['id'] for i in group])
            tested+=1
    return dict(tested=tested,counts=counts,examples=examples,truncated=False)


def export(folders,out):
    require(folders,'empty selection')
    qa=batch_qa(folders)
    atlas=pack(folders,out/'atlas')
    catalog=[]
    for f in folders:
        item=validate_item(f)
        shutil.copytree(f,out/'items'/item['id'])
        catalog.append(dict(id=item['id'],revision=f.name,slot=item['slot']))
    save(out/'catalog.json',dict(items=catalog,qa=qa,body=C['bodySha256'],
        status='candidate',sprites=len(atlas['sprites']),artGate='OPEN'))
    return qa
