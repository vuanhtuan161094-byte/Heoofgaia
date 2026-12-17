"""Small deterministic context router; standard library only."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ROUTES={'asset-engineering':['reference-engineering','asset-compiler','compatibility-engine','asset-production'], 'author':['imagegen-authoring','reference-engineering','fashion-art'], 'master-body':['avatar-decomposition','exact-fitting','fashion-art'], 'face':['avatar-decomposition','alpha-and-material','fashion-art'], 'hair':['avatar-decomposition','exact-fitting','alpha-and-material'], 'clothing':['fashion-art','exact-fitting','asset-production'], 'runtime':['wardrobe-runtime','runtime-acceptance'], 'discover':['skill-discovery'], 'accept':['runtime-acceptance']}
def plan(task):
    names=['context-guard']+ROUTES[task]
    return ['AGENTS.md','NEXT_TASK.md','contract.json']+['skills/'+n+'/SKILL.md' for n in names]
def check():
    c=json.loads((ROOT/'contract.json').read_text()); slots=[s for g in c['groups'].values() for s in g]
    assert len(slots)==len(set(slots))==60
    for p in set(x for t in ROUTES for x in plan(t)):
        f=ROOT/p; assert f.is_file(),p; assert f.stat().st_size<=12288,p
    assert c['status']!='locked'
    return {'groups':len(c['groups']),'slots':len(slots),'skills':len(list((ROOT/'skills').glob('*/SKILL.md'))),'harness_version':2,'art_gate':'OPEN'}
if __name__=='__main__':
    cmd=sys.argv[1] if len(sys.argv)>1 else 'check'
    if cmd=='plan': print('\n'.join(plan(sys.argv[2])))
    elif cmd=='check': print(json.dumps(check()))
    else: raise SystemExit('use plan <task> or check')
