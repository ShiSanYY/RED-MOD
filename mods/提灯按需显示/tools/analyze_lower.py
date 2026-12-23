"""Reuse the read-only archive/parser workflow for the actual lower chart."""
from pathlib import Path
base=Path(__file__).resolve().parent
source=(base/'analyze_assets.py').read_text('utf8')
source=source.replace("'actionchart/bin__/upperaction/1_pc/1_phm/'+n+'.paac' for n in ['basic_upper','basic_upper_lantern']","'actionchart/bin__/loweraction/1_pc/1_phm/'+n+'.paac' for n in ['basic_lower']")
source=source.replace('chart.anim_paths[:16]','chart.anim_paths').replace('action-assets.json','lower-action-assets.json')
source=source[:source.index('for row in result:print')]
exec(compile(source,str(base/'analyze_assets.py'),'exec'))
from match_action_name_hashes import name_hash
import re
tokens=set(re.findall(rb'1_pc/[A-Za-z0-9_./]+\.paa',(ROOT/'research/assets/basic_lower.paac').read_bytes()))
matches=[(b'character/motion/'+p).decode() for p in tokens if name_hash(b'character/motion/'+p)==0xf800ea98]
(ROOT/'research/lower-rejected-key.json').write_text(json.dumps({'key':'0xf800ea98','paths':matches,
 'source_sha256':result[0]['sha256'],'method':'bounded ASCII motion tokens from freshly extracted basic_lower.paac; runtime full-name verification still required'},indent=2),encoding='utf8')
print(matches)
