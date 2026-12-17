"""Verify real source-derived face candidates through existing production tools."""
import json,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from reference_builder import MASTER,sha
from asset_compiler import compile_asset
from asset_validator import validate_item,compatible
from atlas_builder import pack
P=ROOT/'assets/ap03_golden_face'
class GoldenFace(unittest.TestCase):
    def test_real_ap03_compilation(self):
        report=json.loads((P/'report.json').read_text())
        self.assertEqual(sha(MASTER/'master_body.png'),report['bodySha256'])
        self.assertEqual(sha(P/'face_source.png'),report['sourceSha256'])
        self.assertLess(report['registration']['maxResidualPx'],2)
        self.assertEqual(sha(P/'eye_clip_mask.png'),report['eyeClipMaskSha256'])
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);items=[];folders=[];layers=[]
            for spec in sorted(P.glob('spec_*.json')):
                raw=json.loads(spec.read_text());folder=d/raw['slot']
                compile_asset(spec,folder);item=validate_item(folder);items.append(item);folders.append(folder)
                for l in item['layers']:
                    src=next(x for x in raw['layers'] if x['id']==l['id'])
                    original=Image.open(P/src['file']);compiled=Image.open(folder/l['file'])
                    self.assertEqual(original.tobytes(),compiled.tobytes(),'compiled pixel mismatch '+src['file'])
                    layers.append((l['z'],folder/l['file']))
            self.assertEqual(len(items),6);self.assertEqual(len(layers),7);self.assertTrue(compatible(items))
            iris=next(x for x in items if x['slot']=='iris')
            with self.assertRaises(ValueError):compatible([iris])
            a=np.array(Image.open(d/'iris/main.png').getchannel('A'))
            mask=np.array(Image.open(P/'eye_clip_mask.png'))
            self.assertFalse(np.any((a>0)&(mask==0)))
            body=Image.open(MASTER/'master_body.png').copy();comp=body.copy()
            for _,p in sorted(layers,key=lambda x:x[0]):comp.alpha_composite(Image.open(p))
            diff=np.any(np.array(comp)!=np.array(body),axis=2)
            diff[20:224,420:596]=False;self.assertFalse(diff.any())
            atlas=pack(folders,d/'atlas');self.assertEqual(len(atlas['sprites']),7)
