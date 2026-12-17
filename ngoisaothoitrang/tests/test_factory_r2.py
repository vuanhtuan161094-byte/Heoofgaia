import sys,unittest,tempfile,itertools
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from factory_core import BODY, C, SAMPLE, validate_item, sha, compose, compatible
from factory_r2 import build_r2
from factory_matte import refine


class Matte(unittest.TestCase):
    def test_known_background(self):
        # Controlled flat-background challenge. The segmenter never sees the original alpha.
        truth=Image.open(SAMPLE.parent/'sapphire.png')
        plain=Image.new('RGBA',truth.size,(35,225,66,255))
        plain.alpha_composite(truth)
        pred=np.array(refine(plain,mode='segment'))[:,:,3]>127
        gt=np.array(truth)[:,:,3]>127
        iou=np.count_nonzero(pred & gt)/np.count_nonzero(pred|gt)
        print('Earring flat background IoU',iou)
        self.assertGreater(iou,.985)

    def test_guidance(self):
        a=Image.new('RGBA',(64,64),'red')
        a.paste('blue',(0,0,32,64))
        seeds=Image.new('L',a.size,128)
        seeds.paste(0,(0,0,12,64))
        seeds.paste(255,(52,0,64,64))
        mask=refine(a,seeds,'segment').getchannel('A')
        self.assertGreater(mask.getpixel((44,20)),220)
        self.assertLess(mask.getpixel((20,20)),30)
        with self.assertRaises(ValueError):refine(a,Image.new('L',a.size),'segment')


class R2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.result=build_r2(Path(cls.temp.name)/'lib')
        cls.paths=cls.result['paths']
        cls.items={key:validate_item(p) for key,p in cls.paths.items()}

    def test_combinations(self):
        self.assertEqual(len(self.items),19)
        self.assertEqual(sum(len(i['layers']) for i in self.items.values()),22)
        checked=0
        for eye,lip,dress,coat,jewels in itertools.product(['face','amber'],['face','amber'],
                  ['rosalie','nocturne'],[False,True],[False,True]):
            ids=['espresso',dress,'ballet',lip+'_lips',lip+'_brows',eye+'_nose',
                 eye+'_eyes',eye+'_iris',eye+'_lashes']
            if coat:ids.append('aurelia')
            if jewels:ids.append('sapphire_01')
            self.assertTrue(compatible([self.items[k] for k in ids]))
            checked+=1
        self.assertEqual(checked,32)
        for bad in [('face_eyes','amber_iris'),('amber_eyes','face_lashes'),('nocturne','rosalie')]:
            with self.assertRaises(ValueError):compatible([self.items[n] for n in bad])
        for look in self.result['looks'].values():
            self.assertEqual(compose([self.paths[k] for k in look]).size,(1024,1536))
        self.assertEqual(sha(BODY),C['bodySha256'])

    def test_masks(self):
        def alpha(name):
            p=self.paths[name]/self.items[name]['layers'][0]['file']
            return np.array(Image.open(p))[:,:,3]
        coat=alpha('aurelia')
        self.assertGreater(((coat>30)&(coat<220)).sum(),100000)
        self.assertGreater((coat>230).sum(),5000)
        self.assertFalse(alpha('ballet')[:,470:481].any())
        toes=np.array(Image.open(BODY))[1465:,:,3]>160
        self.assertFalse(((alpha('ballet')[1465:]<100)&toes).any())
        for name in ('nocturne','rosalie'):
            skirt=alpha(name)
            self.assertGreater(skirt[640,369],240)
            self.assertLess(skirt[740,315],20)
            self.assertGreater(skirt[740,410],240)
