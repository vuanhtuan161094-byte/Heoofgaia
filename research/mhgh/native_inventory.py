#!/usr/bin/env python3
"""Read-only static inventory of the verified public client; never executes client code."""
import argparse, collections, hashlib, json, pathlib, re, shutil, tempfile, zipfile
EXPECTED="8c4f7974a301fed31694fe891866686aa05dee7b9873472ac6d15961856f068d"
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def inventory(z):
    entries=[i for i in z.infolist() if not i.is_dir()]
    exts=collections.Counter(pathlib.PurePosixPath(i.filename).suffix.lower() or "(none)" for i in entries)
    dirs=collections.Counter("/".join(i.filename.split("/")[:2]) for i in entries)
    categories=collections.Counter()
    for i in entries:
        p=i.filename.lower()
        parts=set(re.split(r"[/_.-]+",p))
        ext=pathlib.PurePosixPath(p).suffix
        if ext in {".mp3",".wav",".ogg",".aac",".m4a",".amr"} or parts & {"audio","sound","music","voice","bgm","sfx"}: categories["audio_candidate"]+=1
        if parts & {"role","roles","character","characters","hero","heroes","npc"}: categories["character_candidate"]+=1
        if ext in {".ani",".anim",".skel",".atlas",".plist",".fnt"} or parts & {"animation","animations","ear","sprite","sprites"}: categories["animation_candidate"]+=1
        if ext in {".fx",".particle",".pfx",".vfx"} or parts & {"particle","particles","effect","effects","vfx","skillname"}: categories["vfx_candidate"]+=1
        if parts & {"ui","gui","interface","widget"}: categories["ui_candidate"]+=1
        if ext in {".pak",".json",".xml",".csv",".db",".sqlite",".lua",".cfg",".ini",".txt"} or parts & {"config","table","tables"}: categories["configuration_candidate"]+=1
        if ext in {".png",".jpg",".jpeg",".webp",".pvr",".pkm",".ktx",".dds",".bmp",".tga"}: categories["image_candidate"]+=1
    libs=sorted({i.filename for i in entries if i.filename.startswith("lib/") and i.filename.endswith(".so")})
    markers=[i.filename for i in entries if re.search(r"(libTTMX\.so|libunity\.so|libil2cpp\.so|libcocos[^/]*\.so|libgodot[^/]*\.so|obb\.bin|server\.zip|ear_table|particle[0-9]+\.fx|map_zhangjie|globalgamemanagers|assets/bin/Data)",i.filename,re.I)]
    # Examine bounded headers of representative ordinary asset entries. No decryption or execution.
    samples=[]
    for ext in [".png",".webp",".pak",".fx",".ani",".atlas",".mp3",".ogg",".bin",".zip"]:
        candidates=[i for i in entries if pathlib.PurePosixPath(i.filename).suffix.lower()==ext and i.file_size>0 and not re.search(r"key|secret|credential|password|token",i.filename,re.I)]
        if candidates:
            i=min(candidates,key=lambda q:q.file_size)
            if not i.flag_bits & 1:
                try:
                    with z.open(i) as f: head=f.read(16)
                    samples.append({"extension":ext,"header_hex":head.hex(),"bytes":i.file_size})
                except (RuntimeError,NotImplementedError,zipfile.BadZipFile): pass
    return {"files":len(entries),"uncompressed_bytes":sum(i.file_size for i in entries),"extensions":dict(exts.most_common()),"top_dirs":dict(dirs.most_common(30)),"candidate_categories_overlap":dict(categories),"native_libraries":libs,"engine_format_markers":markers[:50],"header_samples":samples}
def main():
    p=argparse.ArgumentParser();p.add_argument("xapk",type=pathlib.Path);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args()
    h=digest(a.xapk)
    if h!=EXPECTED: raise ValueError("Unexpected XAPK hash")
    report={"sha256":h,"bytes":a.xapk.stat().st_size,"comparison_v4":{"files":1951,"asset_files":1918,"roles_metadata":161,"heroes":146,"particles":223,"note":"Native candidate counts are not equivalent to converted Web asset counts."}}
    with zipfile.ZipFile(a.xapk) as x,tempfile.TemporaryDirectory() as d:
        for ext in (".apk",".obb"):
            i=next(i for i in x.infolist() if i.filename.endswith(ext))
            path=pathlib.Path(d)/("client"+ext)
            with x.open(i) as f,path.open("wb") as out: shutil.copyfileobj(f,out)
            result={"bytes":path.stat().st_size,"sha256":digest(path),"is_zip":zipfile.is_zipfile(path)}
            if result["is_zip"]:
                with zipfile.ZipFile(path) as z: result.update(inventory(z))
            else:
                with path.open("rb") as f: result["header_hex"]=f.read(16).hex()
            report[ext[1:]]=result
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("MHGH_NATIVE_INVENTORY "+json.dumps(report,separators=(",",":")))
if __name__=="__main__": main()
