import base64, io, json, sys, tempfile, threading, unittest, zipfile
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.request import urlopen, Request
from unittest.mock import patch
from PIL import Image, ImageChops, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import factory as api
import factory_ai as ai
from factory_core import (C,SAMPLE,BODY,ANCHORS,SIZE,REF,sha,mesh,prepare,produce,
                          validate_item,compose,export,batch_qa)


class Factory(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.lib=self.root/'library'
        self.job=json.loads(SAMPLE.read_text())

    def sample(self):
        return produce(self.job,SAMPLE.parent,self.lib)

    def test_pilot(self):
        dest=self.sample()
        self.assertEqual(dest,self.sample())
        layer=validate_item(dest)['layers'][0]
        self.assertLess(layer['registration']['maxResidualPx'],.01)
        diff=ImageChops.difference(compose([dest]),Image.open(BODY)).getbbox(alpha_only=False)
        self.assertTrue(diff and diff[0]>=408 and diff[2]<=608 and diff[1]>=95 and diff[3]<=250)
        self.assertEqual(sha(BODY),C['bodySha256'])
        self.job['layers'][0]['tint']='#702882'
        other=self.sample()
        self.assertNotEqual(other,dest)
        with self.assertRaisesRegex(ValueError,'one version'): batch_qa([dest,other])
        with self.assertRaisesRegex(ValueError,'duplicate'): compose([dest,other])
        export([dest],self.root/'zip')
        src=self.root/'zip/items/sapphire_01/inputs'
        self.assertEqual(produce(json.loads((src/'job.json').read_text()),src,self.lib),dest)

    def test_matte(self):
        raw=Image.new('RGBA',(2,1),(0,255,0,255))
        raw.putpixel((1,0),(90,65,95,128))
        cut=prepare(raw,{'key':'#00ff00'},'opaque',None)
        self.assertEqual(list(cut.getchannel('A').tobytes()),[0,128])
        with self.assertRaisesRegex(ValueError,'sheer'): prepare(raw,{'key':'#00ff00'},'sheer',None)
        mask=self.root/'gray.png'
        Image.new('L',(2,1),128).save(mask)
        self.assertEqual(prepare(cut,{'opacity':.5},'sheer',mask).getpixel((1,0))[3],32)
        Image.new('L',(1,1),128).save(mask)
        with self.assertRaisesRegex(ValueError,'matte'): prepare(raw,{},'opaque',mask)

    def test_warp(self):
        im=Image.new('RGBA',SIZE)
        ImageDraw.Draw(im).rectangle((470,105,550,120),fill='red')
        points={k:ANCHORS[k] for k in REF['REF01']['anchors']}
        spec=dict(sourceAnchors=points,anchorsConfirmed=True)
        result=mesh(im,spec,REF['REF01'])
        self.assertEqual(result.getbbox(),im.getbbox())
        points['eye_image_left_est']=[480,117]
        self.assertTrue(mesh(im,spec,REF['REF01']).getbbox())
        points['eye_image_left_est']=[555,116]
        with self.assertRaisesRegex(ValueError,'folded'): mesh(im,spec,REF['REF01'])

    def test_multiple_layers_and_occlusion(self):
        def add(slot,role,zcolor,**props):
            im=Image.new('RGBA',SIZE)
            ImageDraw.Draw(im).rectangle((475,300,530,450),fill=zcolor)
            im.save(self.root/(slot+'.png'))
            layer=dict(id='aa',role=role,file=slot+'.png',placement={'mode':'master'},**props)
            d=dict(id=slot,layers=[layer],slot=slot,material='sheer')
            if slot=='coat':
                d['layers'].append(dict(layer,id='bb',role='back',hide=[]))
            return produce(d,self.root,self.lib)
        top=add('top','main','red')
        coat=add('coat','front',(0,0,245,150),hide=['top'])
        self.assertEqual(compose([top,coat]).getpixel((500,320)),compose([coat]).getpixel((500,320)))
        dress=add('dress','front','white')
        self.assertEqual(batch_qa([top,dress])['counts']['slot conflict'],1)
        self.assertTrue(batch_qa([top,dress],limit=1)['truncated'])

    def test_bad_source(self):
        self.job['layers'][0]['expected']='fake'
        with self.assertRaisesRegex(ValueError,'source changed'): self.sample()
        self.assertFalse(list(self.lib.glob('*/item.json')))

    def test_batch(self):
        report=api.run_batch([self.root/'missing.json',SAMPLE,SAMPLE],self.lib,self.root/'out')
        self.assertEqual(sum('error' in r for r in report),2)
        self.assertTrue((self.root/'out/candidates/atlas/atlas.json').is_file())

    def start(self,handler):
        srv=ThreadingHTTPServer(('127.0.0.1',0),handler)
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return srv.server_port

    def test_http(self):
        with patch.object(api,'LIB',self.lib):
            url='http://127.0.0.1:'+str(self.start(api.Studio))
            def post(route,data):
                req=Request(url+route,json.dumps(data).encode(),{'Content-Type':'application/json'})
                return urlopen(req,timeout=20).read()
            file='sapphire.png'
            raw=base64.b64encode((SAMPLE.parent/file).read_bytes()).decode()
            result=json.loads(post('/compile',dict(recipe=self.job,files={file:raw})))
            selection={'keys':[result['key']]}
            self.assertEqual(Image.open(io.BytesIO(post('/preview',selection))).size,SIZE)
            self.assertEqual(json.loads(post('/qa',selection))['counts'],{'pass':1})
            self.assertIsNone(zipfile.ZipFile(io.BytesIO(post('/export',selection))).testzip())
            with self.assertRaisesRegex(Exception,'403'):
                urlopen(Request(url+'/config',headers={'Host':'foreign.invalid'}))

    def test_comfy_protocol_with_local_stub(self):
        raw=(SAMPLE.parent/'sapphire.png').read_bytes()
        class Stub(BaseHTTPRequestHandler):
            def do_POST(self):
                data=self.rfile.read(int(self.headers['Content-Length']))
                if self.path=='/upload/image':
                    assert b'Content-Type: image/png' in data
                    self.reply(b'{"name":"ref.png"}')
                else:
                    assert b'ref.png' in data and b'Luxury Manhwa Couture' in data
                    self.reply(b'{"prompt_id":"abc"}')
            def do_GET(self):
                self.reply(b'{"abc":{"outputs":{"3":{"images":[{"filename":"raw.png"}]}}}}'
                           if self.path.startswith('/history/') else raw)
            def reply(self,data):
                self.send_response(200);self.end_headers();self.wfile.write(data)
        graph=self.root/'graph.json'
        graph.write_text(json.dumps({'3':dict(class_type='SaveImage',inputs={'image':'$REFERENCE','text':'$PROMPT'})}))
        with patch.object(ai,'WORK',self.root):
            files=ai.generate('earrings','test',graph,'3',self.root/'raw',self.start(Stub))
        self.assertEqual(files[0]['sha256'],sha(SAMPLE.parent/'sapphire.png'))
        with zipfile.ZipFile(io.BytesIO(api.bundle('earrings','test',self.root/'refs'))) as z:
            self.assertIn('reference.png',z.namelist())

    def test_atlas_multiple_pages(self):
        from atlas_builder import pack
        one=self.sample()
        self.job['id']='second'
        two=self.sample()
        out=self.root/'pages'
        self.job['id']='third'
        three=self.sample()
        a=pack([one,two,three],out,limit=170)
        self.assertEqual(len(a['pages']),2)
        self.assertEqual([s['page'] for s in a['sprites']],[0,0,1])
        for page in a['pages']:
            self.assertEqual(sha(out/page['file']),page['sha256'])
