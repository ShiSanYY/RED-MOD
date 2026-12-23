"""Read-only comparison of controlled actor levels and character tree nodes."""
from live_survey import ROOT, SurveyReader, find_game
import json, struct

g=find_game(); assert g
r=SurveyReader(*g[:3])
try:
 world=r.ptr(g[1]+0x6c2d9f0); manager=r.ptr(world+0x30)
 user=r.ptr(manager+0x58); actor=r.ptr(user+0xd8)
 component=r.ptr(r.ptr(actor+0x68)+0x150)
 identity=r.rtti(component); assert 'ClientKnowledgeActorComponent' in str(identity)
 data=r.ptr(component+0x18)
 baseline=json.loads((ROOT/'research/live-tables.json').read_text())['tables']
 knowledge={e['row']:e for e in baseline['knowledge']['entries']}
 skills={e['row']:e for e in baseline['skill']['entries']}
 scope=json.loads((ROOT/'research/scope.json').read_text())
 rows=[]
 for tree,skill,direct,nodelevel in scope['nodes']:
  s=skills[skill]; row=struct.unpack_from('<H',bytes.fromhex(s['raw']),0xa0)[0]
  k=knowledge[row]; raw=r.read(data+row*24,24)
  current=struct.unpack_from('<I',raw)[0]
  rows.append(dict(tree=tree,skill=skill,knowledge=row,current=current,level_count=len(k['levels']),nodelevel=nodelevel,direct=direct))
 out={'read_only':True,'pid':g[0],'component':identity,'nodes':rows}
 (ROOT/'research/element-fix/upgrade-notice.json').write_text(json.dumps(out,indent=2))
 print(json.dumps([x for x in rows if x['tree']==1 and x['current']<x['level_count']],indent=2))
 print('tree ids',sorted(set(x['tree'] for x in rows)))
finally:r.close()
