"""Exercise the actual UI with the ChromeDriver installed on GitHub Ubuntu runners."""
import base64,json,os,shutil,socket,subprocess,sys,tempfile,threading,time,unittest
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from http.server import ThreadingHTTPServer

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import factory


@unittest.skipUnless(shutil.which('chromedriver') and (shutil.which('google-chrome') or shutil.which('chromium')),
                     'Chrome and ChromeDriver required for browser test')
class FactoryBrowser(unittest.TestCase):
    def test_studio(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(factory,'LIB',Path(temp)/'library'):
            server=ThreadingHTTPServer(('127.0.0.1',0),factory.Studio)
            threading.Thread(target=server.serve_forever,daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0))
                port=sock.getsockname()[1]
            proc=subprocess.Popen(['chromedriver','--port='+str(port)])
            self.addCleanup(proc.wait,10)
            self.addCleanup(proc.terminate)
            def call(path,data=None,method=None):
                req=Request(f'http://127.0.0.1:{port}'+path,None if data is None else json.dumps(data).encode(),
                            {'Content-Type':'application/json'},method=method)
                try:
                    return json.loads(urlopen(req,timeout=25).read())['value']
                except HTTPError as e:
                    self.fail(e.read().decode()[:1000])
            for i in range(50):
                try:
                    call('/status')
                    break
                except OSError: time.sleep(.1)
            chrome={'args':['--headless=new','--window-size=1440,1000','--disable-dev-shm-usage']}
            sid=call('/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','goog:chromeOptions':chrome}}})
            prefix='/session/'+sid['sessionId']
            self.addCleanup(call,prefix,None,'DELETE')
            call(prefix+'/url',{'url':f'http://127.0.0.1:{server.server_port}/'})
            def js(script):
                return call(prefix+'/execute/sync',{'script':script,'args':[]})
            def wait(condition):
                for i in range(900):
                    if js('return '+condition): return
                    time.sleep(.1)
                self.fail(js('return document.body.innerText'))
            wait("document.body.dataset.ready==='true'")
            js("document.getElementById('sample').click()")
            wait("document.querySelector('output').textContent.includes('1 món')")
            self.assertGreater(js("return document.querySelector('canvas').getContext('2d').getImageData(443,140,1,1).data[3]"),0)
            js("document.getElementById('qa').click()")
            wait("document.querySelector('pre').textContent.includes('Đạt 1 / 1')")
            self.assertTrue(js("return document.querySelector('article').getBoundingClientRect().bottom <= innerHeight+2"))
            self.assertTrue(js("const c=document.querySelector('canvas').getBoundingClientRect(), s=document.getElementById('stage').getBoundingClientRect();return c.top+127*c.height/1536>s.top && c.top+204*c.height/1536<s.bottom"))
            if os.getenv('GITHUB_ACTIONS')=='true':
                proof=ROOT/'build/proof'
                proof.mkdir(parents=True,exist_ok=True)
                (proof/'factory-studio.png').write_bytes(base64.b64decode(call(prefix+'/screenshot')))
            js("document.getElementById('clear').click()")
            wait("document.querySelector('output').textContent.includes('0 món')")
            for look,n in [('sapphire',12),('amber',9),('cross',11)]:
                js(f"document.getElementById('{look}').click()")
                wait(f"document.querySelector('output').textContent.includes('· {n} món')")
                self.assertEqual(js("return document.querySelectorAll('#library input:checked').length"),n)
                if os.getenv('GITHUB_ACTIONS')=='true':
                    (proof/('studio-'+look+'.png')).write_bytes(base64.b64decode(call(prefix+'/screenshot')))
