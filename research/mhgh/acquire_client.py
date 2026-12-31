#!/usr/bin/env python3
"""Retrieve public distribution URLs, verify bytes and inspect APKs. No installation."""
import argparse, hashlib, json, pathlib, re, shutil, subprocess, tempfile, urllib.request, urllib.parse, zipfile
from html.parser import HTMLParser

class DownloadLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag != "a": return
        url = dict(attrs).get("href", "")
        if url.startswith("https://d.apkpure.net/b/XAPK/mobi.mgh.mong.daihiep?"):
            self.links.append(url)
def safe_request(url):
    if urllib.parse.urlparse(url).hostname not in {"apkpure.net", "d.apkpure.net"}:
        raise ValueError("Unexpected initial distribution host")
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"MHGH research archive verifier/1.0"}), timeout=45)

def verify_apk(p, package):
    sdk=pathlib.Path(__import__('os').environ.get('ANDROID_HOME','/nonexistent'))
    for d in sorted((sdk/'build-tools').glob('*'),reverse=True):
        if (d/'apksigner').is_file() and (d/'aapt').is_file():
            sig=subprocess.run([str(d/'apksigner'),'verify','--print-certs',str(p)],capture_output=True,text=True)
            info=subprocess.run([str(d/'aapt'),'dump','badging',str(p)],capture_output=True,text=True)
            if sig.returncode or info.returncode: raise ValueError("APK signature/package inspection failed")
            line=next((l for l in info.stdout.splitlines() if l.startswith("package:")),"")
            if f"name='{package}'" not in line: raise ValueError("Unexpected package")
            certs=[l for l in sig.stdout.splitlines() if "certificate SHA-256 digest:" in l or "certificate SHA-1 digest:" in l]
            if not any("e2483d73262add13fcba15633ddad5dacac3be0b" in l.lower().replace(":","") for l in certs):
                raise ValueError("Signer differs from distributor-reported fingerprint")
            return {"package_line":line,"certificates":certs}
    raise RuntimeError("Android SDK build-tools unavailable")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("out",type=pathlib.Path)
    args=ap.parse_args()
    lock=json.loads(pathlib.Path(__file__).with_name("client-lock.json").read_text())
    v=next(x for x in lock["versions"] if x["version"]==args.version)
    url=v.get("direct_url")
    if not url:
        with safe_request(v["url"]) as resp:
            parser=DownloadLinks(); parser.feed(resp.read(2_000_000).decode("utf-8","replace"))
        pinned=[u for u in parser.links if "versionCode=" in u]
        if len(set(pinned))!=1: raise ValueError("No unambiguous version-pinned public download URL")
        url=pinned[0]
    args.out.mkdir(parents=True,exist_ok=True)
    dest=args.out/f"MHGH-{args.version}.xapk"
    tmp=dest.with_suffix(".part")
    h=hashlib.sha256()
    try:
        with safe_request(url) as resp, tmp.open("wb") as out:
            while True:
                b=resp.read(1024*1024)
                if not b: break
                out.write(b); h.update(b)
                if out.tell()>1_100_000_000: raise ValueError("Unexpected size")
        digest=h.hexdigest()
        if digest != v["sha256_reported"]: raise ValueError("SHA256 mismatch: "+digest)
        if not zipfile.is_zipfile(tmp): raise ValueError("Not an archive")
        with zipfile.ZipFile(tmp) as z, tempfile.TemporaryDirectory() as d:
            apks=[i for i in z.infolist() if i.filename.endswith(".apk")]
            if not apks: raise ValueError("No APK")
            checks=[]
            for n,i in enumerate(apks):
                if i.file_size>300_000_000: raise ValueError("APK too large")
                p=pathlib.Path(d)/f"{n}.apk"
                with z.open(i) as f,p.open("wb") as out: shutil.copyfileobj(f,out)
                checks.append(verify_apk(p,lock["package"]))
            entries=z.infolist()
            info={"version":args.version,"sha256":digest,"bytes":tmp.stat().st_size,"apk_checks":checks,"archive_entries":len(entries),"obb_entries":[{"name":i.filename,"bytes":i.file_size} for i in entries if i.filename.endswith(".obb")]}
        tmp.replace(dest)
        print(json.dumps(info,ensure_ascii=False))
    finally:
        if tmp.exists(): tmp.unlink()
if __name__=="__main__": main()
