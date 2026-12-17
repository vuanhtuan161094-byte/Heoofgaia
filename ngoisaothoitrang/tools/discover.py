"""Filter reviewed source registry by task; never downloads or executes third-party code."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
q=' '.join(sys.argv[1:]).lower()
for x in json.loads((root/'sources.json').read_text()):
    if not q or any(w in json.dumps(x).lower() for w in q.split()): print(x['id'],x['status'],x['url'])
