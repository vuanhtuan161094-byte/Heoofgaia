"""Import a prior local proof ZIP without overwriting source project files."""
from pathlib import Path,PurePosixPath
import sys,zipfile,shutil
root=Path(__file__).resolve().parents[1]; dest=root/'evidence'/'avatar_v2'
if dest.exists(): raise SystemExit('Evidence already exists; archive/version it first')
with zipfile.ZipFile(sys.argv[1]) as z:
    members=[m for m in z.infolist() if not m.is_dir()]
    if sum(m.file_size for m in members)>100*1024*1024: raise SystemExit('Archive too large')
    paths=[PurePosixPath(m.filename) for m in members]
    if any(p.is_absolute() or '..' in p.parts or '\\' in str(p) for p in paths): raise SystemExit('Unsafe archive path')
    prefix=paths[0].parts[0] if all(len(p.parts)>1 and p.parts[0]==paths[0].parts[0] for p in paths) else None
    rel=[Path(*p.parts[1:]) if prefix else Path(*p.parts) for p in paths]
    if Path('contract.json') not in rel or Path('index.html') not in rel: raise SystemExit('Wrong proof archive')
    if len(set(rel))!=len(rel): raise SystemExit('Duplicate archive path')
    for m,p in zip(members,rel):
        target=dest/p; target.parent.mkdir(parents=True,exist_ok=True)
        with z.open(m) as src,target.open('wb') as out: shutil.copyfileobj(src,out)
print(dest)
