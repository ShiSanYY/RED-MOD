from pathlib import Path
import json,collections
for p in Path('mods/马上武器安放/research/draw-stow-left').glob('*playback2850.jsonl'):
 names=collections.Counter();rows=p.read_text().splitlines()
 for l in rows:
  r=json.loads(l)
  for ch in r.get('channels',[]):
   for n in ch.get('query_chain',[]):
    name=n.get('embedded_request',{}).get('resource_name',{}).get('text')
    if name:names[name]+=1
 print(p.name,len(rows));print('\n'.join(str(x) for x in names.items()))
p=Path('mods/马上武器安放/research/draw-stow-left/20260915T130808Z.jsonl');rows=[json.loads(l) for l in p.read_text().splitlines()];print('charts',collections.Counter(c['chart'] for r in rows for c in r.get('chart',{}).get('channels',[])));print('parent',collections.Counter(r.get('parent_id') for r in rows if 'parent_id' in r))
