#!/usr/bin/env python3
"""Inspect user-supplied authorized APK/XAPK/ZIP files without executing or extracting."""
import argparse, collections, hashlib, json, pathlib, zipfile
def scan(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    out={"file":p.name,"bytes":p.stat().st_size,"sha256":h.hexdigest()}
    if zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            entries=z.infolist()
            out["entries"]=len(entries)
            out["extensions"]=dict(collections.Counter(pathlib.PurePosixPath(i.filename).suffix.lower() for i in entries if not i.is_dir()))
            out["native_markers"]=[i.filename for i in entries if i.filename.endswith((".so",".apk",".obb","server.zip","obb.bin"))]
            if "manifest.json" in z.namelist() and z.getinfo("manifest.json").file_size < 1000000:
                try:
                    m=json.loads(z.read("manifest.json"))
                    out["xapk_declared_package"]=m.get("package_name")
                    out["xapk_declared_version"]=m.get("version_name")
                except (ValueError,UnicodeError): pass
    return out
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("files",nargs="+",type=pathlib.Path)
    a.add_argument("--lock",type=pathlib.Path,default=pathlib.Path(__file__).with_name("client-lock.json"))
    args=a.parse_args()
    lock=json.loads(args.lock.read_text(encoding="utf-8"))
    expected={x["sha256_reported"]:x["version"] for x in lock["versions"] if x["sha256_reported"]}
    for f in args.files:
        out=scan(f)
        out["matches_reported_hash_version"]=expected.get(out["sha256"])
        print(json.dumps(out,ensure_ascii=False))
