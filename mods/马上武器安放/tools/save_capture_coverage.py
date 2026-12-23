from pathlib import Path
import json,collections
m=Path('mods/马上武器安放');p=m/'research/draw-stow-left/20260915T130808Z.jsonl';rows=[json.loads(l) for l in p.read_text().splitlines()];coverage=collections.Counter()
for r in rows:
 for a in r.get('equipment',{}).get('attachments',[]):
  coverage[(r.get('parent_id'),a['name'],str(a.get('scene',{}).get('sockets')))]+=1
out={'user_completed':True,'scope':'Kliff only; LEFT horse side; replace secondary back draw/stow with corresponding primary waist animation','coverage':[{'parent':k[0],'model':k[1],'sockets':k[2],'samples':v} for k,v in coverage.items()],'limitations':['Separate reads are not atomic. Existing main sampler used legacy playback query RVAs; it captured chart states/configuration and attachments, but animation names need resolving from recorded state configurations. Supplemental 2850 playback sampler began after some actions. Do not claim exact animation mapping verified.'],'runtime_writes':False}
(m/'research/draw-stow-left/COVERAGE.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(out['coverage'],ensure_ascii=False))
