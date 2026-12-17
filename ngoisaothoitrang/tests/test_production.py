import json,sys,tempfile,unittest
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from reference_builder import build,load_contract,MASTER,sha
from asset_compiler import compile_asset,canonical
from asset_validator import validate_item,compatible
from asset_extractor import apply_matte
from atlas_builder import pack
class Production(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name);self.c=load_contract()
    def fixture(self,slot='top',reference='REF04',**changes):
        im=Image.new('RGBA',(1024,1536));ImageDraw.Draw(im).rectangle((445,300,560,450),fill=(200,90,80,255));im.save(self.d/'raw.png')
        s={'id':'fixture','slot':slot,'bodyVersion':self.c['bodyVersion'],'bodySha256':self.c['bodySha256'],'pose':self.c['pose'],'reference':reference,'material':'opaque','layers':[{'id':'main','role':'main','file':'raw.png','placement':{'mode':'master'}}]}
        s.update(changes);p=self.d/'spec.json';p.write_text(json.dumps(s));return p
    def test_references(self):
        r=build(self.d/'refs');self.assertEqual(len(r),14)
        master=Image.open(MASTER/'master_body.png')
        for a in r:
            x,y,x1,y1=a['box'];im=Image.open(self.d/'refs'/a['id']/'reference.png')
            self.assertEqual(im.resize((x1-x,y1-y),Image.Resampling.NEAREST).tobytes(),master.crop(a['box']).tobytes())
    def test_master_hash(self): self.assertEqual(sha(MASTER/'master_body.png'),self.c['bodySha256'])
    def test_compile_and_atlas(self):
        d=self.d/'compiled';compile_asset(self.fixture(),d);v=validate_item(d)
        self.assertEqual(v['layers'][0]['bbox'],[445,300,561,451]);a=pack([d],self.d/'atlas')
        s=a['sprites'][0];x,y,w,h=s['rect'];im=Image.open(self.d/'atlas'/a['pages'][0]['file'])
        rebuilt=Image.new('RGBA',(1024,1536));rebuilt.paste(im.crop((x,y,x+w,y+h)),tuple(s['offset']))
        self.assertEqual(rebuilt.tobytes(),Image.open(d/'main.png').tobytes())
    def test_bad_pose(self):
        with self.assertRaisesRegex(ValueError,'body/pose'):compile_asset(self.fixture(pose='wrong'),self.d/'out')
    def test_bad_bounds(self):
        with self.assertRaisesRegex(ValueError,'workspace'):compile_asset(self.fixture(slot='earrings',reference='REF10'),self.d/'out')
    def test_bad_reference(self):
        with self.assertRaisesRegex(ValueError,'reference'):compile_asset(self.fixture(reference='REF00'),self.d/'out')
    def test_bad_alpha(self):
        p=self.fixture();Image.new('RGBA',(1024,1536),(3,4,5,255)).save(self.d/'raw.png')
        with self.assertRaisesRegex(ValueError,'transparent'):compile_asset(p,self.d/'out')
    def test_clip(self):
        im=Image.new('RGBA',(4,4),(100,20,20,200));m=Image.new('L',(4,4),128)
        self.assertEqual(apply_matte(im,m).getpixel((1,1))[3],100)
    def test_reference_mapping(self):
        r=self.c['references'][1];x,y,x1,y1=r['box'];s=r['scale'];im=Image.new('RGBA',((x1-x)*s,(y1-y)*s))
        ImageDraw.Draw(im).rectangle((20*s,30*s,30*s-1,40*s-1),fill=(50,50,50,255))
        out,_=canonical(im,{'mode':'exact_reference'},r)
        self.assertEqual(out.getpixel((x+25,y+35)),(50,50,50,255))
    def test_unconfirmed(self):
        with self.assertRaisesRegex(ValueError,'confirmed'):canonical(Image.new('RGBA',(100,100)),{'mode':'registered_crop'},self.c['references'][1])
    def test_registration(self):
        r=self.c['references'][1];im=Image.new('RGBA',(160,200));ImageDraw.Draw(im).rectangle((60,70,90,90),fill=(50,50,50,255))
        p={'mode':'registered_crop','anchorsConfirmed':True,'sourceAnchors':{'head_top':[79,7],'chin':[78,186]}}
        out,m=canonical(im,p,r);self.assertLess(m['maxResidualPx'],1e-6);self.assertEqual(out.getpixel((505,100)),(50,50,50,255))
    def test_registration_reject(self):
        r=self.c['references'][1];p={'mode':'registered_crop','anchorsConfirmed':True,'sourceAnchors':{'head_top':[79,7],'chin':[78,186],'ear_image_left':[75,20]}}
        with self.assertRaisesRegex(ValueError,'residual'):canonical(Image.new('RGBA',(160,200)),p,r)
    def test_compatibility(self):
        d={'id':'a','slot':'dress','bodyVersion':self.c['bodyVersion'],'bodySha256':self.c['bodySha256'],'pose':self.c['pose']}
        with self.assertRaisesRegex(ValueError,'slot conflict'):compatible([d,{**d,'id':'b','slot':'top'}])
        with self.assertRaisesRegex(ValueError,'eye family'):compatible([{**d,'slot':'eyes','fitFamily':'a'},{**d,'id':'b','slot':'iris','fitFamily':'b'}])
    def test_tamper(self):
        d=self.d/'compiled';compile_asset(self.fixture(),d);(d/'main.png').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'hash'):validate_item(d)
if __name__=='__main__':unittest.main()
