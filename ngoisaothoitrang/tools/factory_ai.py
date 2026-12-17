"""Opt-in CLI for a trusted user-supplied local ComfyUI API workflow."""
import argparse, time, uuid, json, io, hashlib
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.parse import urlencode
from factory import WORK,build,reference_job,Path,save,require
from PIL import Image


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        raise ValueError('local redirects disabled')


def generate(slot,brief,workflow,output_node,out,port=8188,timeout=300):
    out.mkdir(parents=True,exist_ok=False)
    refs=WORK/'refs'
    build(refs)
    job=reference_job(slot,brief,refs)
    save(out/'job.json',job)
    image=(refs/job['reference']['id']/'reference.png').read_bytes()
    graph=json.loads(workflow.read_text())
    require(output_node in graph and graph[output_node]['class_type']=='SaveImage','select SaveImage node')
    fields=[(node['inputs'],key,value) for node in graph.values()
            for key,value in node['inputs'].items() if isinstance(value,str)]
    require({'$REFERENCE','$PROMPT'}<={v for _,_,v in fields},'missing reference or prompt input')
    http=build_opener(ProxyHandler({}),NoRedirect)
    def call(path,payload=None,kind='application/json'):
        req=Request('http://127.0.0.1:'+str(int(port))+path,data=payload,headers={'Content-Type':kind})
        with http.open(req,timeout=30) as response:
            data=response.read(32*1024*1024+1)
            require(len(data)<=32*1024*1024,'response too large')
            return data
    token=uuid.uuid4().hex
    header=f'--{token}\r\nContent-Disposition: form-data; name="image"; filename="{token}.png"\r\nContent-Type: image/png\r\n\r\n'
    uploaded=json.loads(call('/upload/image',header.encode()+image+f'\r\n--{token}--\r\n'.encode(),
                            'multipart/form-data; boundary='+token))
    for inputs,key,value in fields:
        if value=='$PROMPT': inputs[key]=job['prompt']
        if value=='$REFERENCE': inputs[key]=uploaded['name']
    pid=json.loads(call('/prompt',json.dumps({'prompt':graph}).encode()))['prompt_id']
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        row=json.loads(call('/history/'+pid)).get(pid)
        if row:
            require(row.get('status',{}).get('status_str')!='error','local workflow failed')
            files=[]
            for i,info in enumerate(row['outputs'][output_node]['images']):
                raw=call('/view?'+urlencode(info))
                with Image.open(io.BytesIO(raw)) as im:
                    require(im.format=='PNG' and im.width*im.height<=16000000,'expected PNG up to 16MP')
                    im.verify()
                path=out/f'raw-{i}.png'
                path.write_bytes(raw)
                files.append(dict(file=path.name,sha256=hashlib.sha256(raw).hexdigest()))
            require(files,'no output images')
            save(out/'run.json',dict(promptId=pid,graph=graph,files=files,status='raw-review-only'))
            return files
        time.sleep(1)
    raise TimeoutError('job may still be running locally: '+pid)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('slot','brief','workflow','output_node','out'):
        p.add_argument(arg,type=Path if arg in ('workflow','out') else str)
    print(generate(**vars(p.parse_args())))
