"""Exercise compiler on synthetic geometric fixtures, not game art."""
import argparse,json,tempfile
from pathlib import Path
from PIL import Image,ImageDraw
from reference_builder import build,load_contract,MASTER
from asset_compiler import compile_asset
from asset_validator import validate_item,compatible
from atlas_builder import pack
from factory_package import package
def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);c=load_contract()
    refs=build(out/'refs')
    fixtures=out/'fixtures';fixtures.mkdir()
    folders=[]
    for slot,ref,box in [('top','REF04',(445,300,560,450)),('skirt','REF05',(425,490,585,640)),('earrings','REF10',(438,140,450,160))]:
        im=Image.new('RGBA',tuple(c['canvas']));ImageDraw.Draw(im).rectangle(box,fill=(85,110,160,220))
        p=fixtures/(slot+'.png');im.save(p)
        spec={'id':'fixture_'+slot,'slot':slot,'bodyVersion':c['bodyVersion'],'bodySha256':c['bodySha256'],'pose':c['pose'],'reference':ref,'material':'opaque','layers':[{'id':'main','role':'main','file':p.name,'placement':{'mode':'master'}}]}
        s=fixtures/(slot+'.json');s.write_text(json.dumps(spec));dest=out/'compiled'/slot
        compile_asset(s,dest);folders.append(dest)
    items=[validate_item(f) for f in folders];compatible(items);atlas=pack(folders,out/'atlas')
    im=Image.open(MASTER/'master_body.png').copy()
    all_layers=sorted([(l['z'],f/l['file']) for f,d in zip(folders,items) for l in d['layers']])
    for _,p in all_layers:im.alpha_composite(Image.open(p))
    im.save(out/'fixture_composite.png')
    report={'references':len(refs),'compiledSyntheticItems':len(items),'atlasSprites':len(atlas['sprites']),'atlasPages':len(atlas['pages']),'artGate':'OPEN','fixtures':'geometric shapes only; not commercial assets','browser':'not run'}
    from factory_r2 import build_r2
    from factory_core import export
    from factory_matrix import render_matrix
    with tempfile.TemporaryDirectory() as tmp:
        real=build_r2(Path(tmp)/'library',out/'R2')
        report['realCandidateQA']=export(list(real['paths'].values()),out/'R2/pack')
        report['atlasOutfits']=render_matrix(out/'R2')
        report['browser']='see separate studio screenshots if ChromeDriver is available'
    report['factoryPackageSha256']=package(out/'Fashion-Asset-Factory.zip')
    (out/'report.json').write_text(json.dumps(report,indent=2));return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();print(json.dumps(run(a.out)))
