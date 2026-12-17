"""Loopback studio and repeatable batch runner for Fashion Harness V2."""
import threading, argparse, base64, io, re, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from reference_builder import build
from factory_core import (ROOT,C,ANCHORS,ROLES,REF,BODY,SAMPLE,Path,sha,json,require,
                          produce,compose,batch_qa,export,tempfile,save,recipe_files)

WEB=ROOT/'factory'
WORK=ROOT/'build/factory'
LIB=WORK/'library'
PRESET_LOCK=threading.Lock()


def presets():
    from factory_r2 import build_r2
    with PRESET_LOCK:
        if not hasattr(presets,'data') or not all(p.is_dir() for p in presets.data['paths'].values()):
            presets.data=build_r2(LIB)
        data=presets.data
        return {name:[data['paths'][key].name for key in ids] for name,ids in data['looks'].items()}


def reference_job(slot,brief,refs):
    ref=C['slots'][slot][0]
    meta=json.loads((refs/ref/'reference.json').read_text())
    prompt=('Luxury Manhwa Couture. Draw one original '+slot+' asset only. '+brief+
        '. Use the supplied reference only for geometry. Match its exact canvas and landmarks. '
        'Transparent background. No body, skin patches, text or scene. Preserve fine alpha edges.')
    return {'slot':slot,'prompt':prompt,'reference':meta,'status':'needs human matte and anchor review'}


def bundle(slot,brief,refs):
    job=reference_job(slot,brief,refs)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted((refs/job['reference']['id']).iterdir()):
            z.write(f,f.name)
        z.writestr('job.json',json.dumps(job,ensure_ascii=False,indent=2))
        z.writestr('prompt.txt',job['prompt'])
    return buf.getvalue()


def selected(keys):
    require(isinstance(keys,list) and len(keys)<=128,'select up to 128 candidates')
    require(all(re.fullmatch('[A-Za-z0-9_-]{1,64}-[a-f0-9]{16}',k) for k in keys),'bad revision')
    return [LIB/k for k in keys]


def upload(d):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name in set(recipe_files(d['recipe'])):
            require(re.fullmatch('[A-Za-z0-9_-]+[.]png',name),'invalid filename')
            (root/name).write_bytes(base64.b64decode(d['files'][name],validate=True))
        return produce(d['recipe'],root,LIB)


class Studio(BaseHTTPRequestHandler):
    def send_data(self,data,kind='application/json',code=200):
        if kind=='application/json':
            data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' blob: data:; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        host=self.headers.get('Host','')
        return (host in ('127.0.0.1:'+str(self.server.server_port),'localhost:'+str(self.server.server_port))
                and self.headers.get('Origin','http://'+host)=='http://'+host)

    def do_GET(self):
        if not self.allowed(): return self.send_error(403)
        path=urlsplit(self.path).path
        if path=='/config':
            return self.send_data(dict(contract=C,anchors=ANCHORS,roles=ROLES,
                sample=json.loads(SAMPLE.read_text())))
        if path=='/library':
            return self.send_data([dict(key=p.parent.name,item=json.loads(p.read_text()))
                for p in sorted(LIB.glob('*/item.json'),key=lambda f:f.stat().st_mtime,reverse=True)
                if re.fullmatch('[A-Za-z0-9_-]+-[a-f0-9]{16}',p.parent.name)])
        files={'/':(WEB/'index.html','text/html; charset=utf-8'),'/app.js':(WEB/'app.js','text/javascript'),
               '/style.css':(WEB/'style.css','text/css'),'/body.png':(BODY,'image/png'),
               '/sample.png':(SAMPLE.parent/'sapphire.png','image/png')}
        if path in files:
            f,mime=files[path]
            return self.send_data(f.read_bytes(),mime)
        self.send_error(404)

    def do_POST(self):
        if not self.allowed() or self.headers.get('Content-Type')!='application/json':
            return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            require(0<n<=64*1024*1024,'request up to 64 MiB')
            d=json.loads(self.rfile.read(n))
            if self.path=='/r2':return self.send_data(presets())
            if self.path=='/compile':
                return self.send_data(dict(key=upload(d).name))
            if self.path=='/reference':
                return self.send_data(bundle(d['slot'],d['brief'][:1500],WORK/'refs'),'application/zip')
            fs=selected(d['keys'])
            if self.path=='/qa':
                return self.send_data(batch_qa(fs))
            if self.path=='/preview':
                buf=io.BytesIO()
                compose(fs).save(buf,'PNG')
                return self.send_data(buf.getvalue(),'image/png')
            if self.path=='/export':
                with tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp)
                    export(fs,root)
                    buf=io.BytesIO()
                    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
                        for f in sorted(root.rglob('*')):
                            if f.is_file(): z.write(f,f.relative_to(root))
                    return self.send_data(buf.getvalue(),'application/zip')
            self.send_error(404)
        except Exception as e:
            self.send_data({'error':str(e) or type(e).__name__},code=400)


def run_batch(recipes,library,out):
    out.mkdir(parents=True,exist_ok=False)
    good=[]
    report=[]
    for p in recipes:
        try:
            d=json.loads(p.read_text())
            dest=produce(d,p.parent,library)
            require(all(f.name[:-17]!=dest.name[:-17] for f in good),'duplicate ID in this batch')
            good.append(dest)
            report.append(dict(file=str(p),revision=dest.name))
        except Exception as e:
            report.append(dict(file=str(p),error=str(e)))
    save(out/'batch.json',report)
    if good:
        export(good,out/'candidates')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--open',action='store_true')
    parser.add_argument('--batch',type=Path,nargs='+')
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    if args.batch:
        if not args.out: parser.error('supply a fresh --out directory')
        report=run_batch(args.batch,LIB,args.out)
        print(json.dumps(report,indent=2))
        raise SystemExit(int(any('error' in row for row in report)))
    build(WORK/'refs')
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Studio)
    print('Fashion Asset Factory · http://127.0.0.1:'+str(server.server_port),flush=True)
    if args.open:
        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{server.server_port}/")
    server.serve_forever()
