from pathlib import Path
import sys,json,struct
m=Path('mods/马上武器安放').resolve();sys.path.insert(0,str(m.parents[1]/'mods/火枪免装弹/tools'));from inspect_tables import discover
out={}
for p in (m/'research/extracted').rglob('*.paac'):
 d=p.read_bytes();ts=discover(d);out[p.stem]=ts;print(p.stem,[(i,t['count']) for i,t in enumerate(ts)])
 for i,t in enumerate(ts):
  for e in t['entries']:
   if 'weapon' in e['text'].lower() and ('_in' in e['text'] or '_out' in e['text'] or 'weaponin' in e['text'] or 'weaponout' in e['text']):print(i,e['index'],e['text'])
(m/'research/animation-tables.json').write_text(json.dumps(out,indent=2))
