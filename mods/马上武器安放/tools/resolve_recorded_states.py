from pathlib import Path
import json,struct,collections
m=Path('mods/马上武器安放');tables=json.loads((m/'research/animation-tables.json').read_text());files={p.stem:p.read_bytes() for p in (m/'research/extracted').rglob('*.paac')};result={};unmatched=0
for line in (m/'research/draw-stow-left/20260915T130808Z.jsonl').read_text().splitlines():
 row=json.loads(line)
 for layout in row.get('layout',[]):
  ch=next((x for x in row['chart']['channels'] if x['channel']==layout['channel']),None)
  if not ch or not layout.get('identity_stable') or not layout.get('child_0x38'):continue
  name=ch['chart'].split('/')[-1]
  if name not in files:continue
  raw=bytes.fromhex(layout['child_0x38']['bytes']);d=files[name];pos=d.find(raw)
  if pos<0 or d.find(raw,pos+1)>=0:unmatched+=1;continue
  clip=struct.unpack_from('<H',d,pos+144)[0];duration=struct.unpack_from('<f',d,pos+4)[0]
  paths=next(t['entries'] for t in tables[name] if any(x['text'].endswith('.paa') for x in t['entries']))
  path=paths[clip]['text'] if clip<len(paths) else None
  key=(name,pos);entry=result.setdefault(key,{'chart':name,'offset':hex(pos),'clip_index':clip,'clip':path,'duration':duration,'first':row['t'],'last':row['t'],'samples':0});entry['samples']+=1;entry['last']=row['t']
report={'method':'Unique exact 128-byte captured configuration match against current archive chart; clip index from header+144. No inferred pointer reuse.','unmatched_samples':unmatched,'states':list(result.values())}
(m/'research/draw-stow-left/RESOLVED-STATES.json').write_text(json.dumps(report,indent=2))
for x in result.values():
 if x['clip'] and ('weapon_in' in x['clip'] or 'weapon_out' in x['clip']):print(x)
print('resolved states',len(result),'unmatched',unmatched)
