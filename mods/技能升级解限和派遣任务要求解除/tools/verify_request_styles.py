"""Offline native mapping and complete retained skill-level coverage, not gameplay."""
from pathlib import Path
import json,struct,hashlib
from collections import Counter
from code import pe
root=Path(__file__).resolve().parents[1]
u32=lambda at:struct.unpack('<I',pe.get_data(at,4))[0]
for reason,style in [(14,1),(15,2),(19,3),(20,5)]:
 at=u32(0x236aee8+pe.get_data(0x236af04+reason,1)[0]*4)
 assert pe.get_data(at,3)==bytes([0xb0,style,0xc3])
# Native eligibility accepts reason22 directly, independent of definition style.
assert pe.get_data(0xe0ab876,6)==bytes.fromhex('4180f9167475')
assert pe.get_data(0xe0ab8f1,2)==bytes.fromhex('b001')
tables=json.loads((root/'research/live-tables.json').read_text())['tables']
knowledge={e['row']:e for e in tables['knowledge']['entries']}
for e in json.loads((root/'research/element-fix/live-elements.json').read_text())['knowledge']:knowledge[e['row']]=e
targets=json.loads((root/'research/element-fix/auto-targets.json').read_text())
levels=[]
for sr,sk,kr,kk,cap,_,parent in targets:
 entry=knowledge[kr];assert entry['key']==kk and len(entry['levels'])==cap
 for n,level in enumerate(entry['levels'],1):
  styles=set(bytes.fromhex(x['raw'])[0x44] for x in level['learn'])
  assert styles and styles<={0,1,2,3,5},(sk,n,styles)
  style=next(x for x in [3,5,1,2,0] if x in styles)
  reason={0:22,1:14,2:15,3:19,5:20}[style]
  levels.append({'skill':sk,'level':n,'styles':sorted(styles),'reason':reason})
assert next(x for x in levels if x['skill']==10074)['reason']==20
result={'status':'PASS','targets':len(targets),'levels':len(levels),
 'reason_counts':dict(Counter(x['reason'] for x in levels)),
 'coverage':levels,'gameplay_verified':False,
 'note':'Retained definitions only. Runtime re-reads each requested level; unknown types stop without sending.'}
(root/'research/stall-10074/REQUEST-STYLES.json').write_text(json.dumps(result,indent=2))
print('PASS:',result['targets'],'skills,',result['levels'],'levels;',result['reason_counts'])
