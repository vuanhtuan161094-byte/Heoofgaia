"""Package the runnable studio only. Exclude user drafts, rejected art and legacy game."""
from zipfile import ZipFile, ZIP_DEFLATED
from reference_builder import ROOT, MASTER, load_contract, sha
from asset_compiler import require


def package(out):
    require(sha(MASTER/'master_body.png')==load_contract()['bodySha256'],'master changed')
    paths=['Start-Factory.cmd','production/contract_v2.json','production/requirements.txt',
           'factory/index.html','factory/style.css','factory/app.js','factory/README.md',
           'factory/sample/sapphire.json','factory/sample/sapphire.png']
    paths+=['factory/r2/'+n for n in ['sources.json','hair.png','face.png','amber.png','coat.png',
                                     'dress.png','rose.png','shoes.png']]
    paths+=['assets/master_golden_v1/'+n for n in ['manifest.json','master_body.png','source.webp']]
    paths+=['tools/'+n+'.py' for n in ['factory','factory_r2','factory_matte','factory_ai','factory_core','asset_extractor',
                                      'asset_compiler','asset_validator','reference_builder','atlas_builder']]
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        for path in sorted(paths):
            z.write(ROOT/path,'Fashion-Asset-Factory/'+path)
    with ZipFile(out) as z:
        require(z.testzip() is None,'corrupt package')
    return sha(out)
