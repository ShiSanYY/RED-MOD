"""Generate exact character skill identities and original level caps."""
from pathlib import Path
import json,struct
root=Path(__file__).resolve().parents[1]
t=json.loads((root/'research/live-tables.json').read_text())['tables']
scope=json.loads((root/'research/scope.json').read_text())
sk={x['row']:x for x in t['skill']['entries']}
kn={x['row']:x for x in t['knowledge']['entries']}
targets=[]
for row in sorted(set(n[1] for n in scope['nodes'])):
 s=sk[row]; kr=struct.unpack_from('<H',bytes.fromhex(s['raw']),0xa0)[0]; k=kn[kr]
 cap=len(k['levels']); assert 0<cap<=100
 targets.append([row,s['key'],kr,k['key'],cap,0x13,999])
assert len(targets)==162
for base,branches in [(1025,range(1026,1030)),(1030,range(1031,1035)),(1035,range(1036,1040))]:
 parent=next(i for i,t in enumerate(targets) if t[0]==base)
 for row in branches:
  s=sk[row];kr=struct.unpack_from('<H',bytes.fromhex(s['raw']),0xa0)[0];k=kn[kr]
  assert len(k['levels'])==1 and any(bytes.fromhex(a['raw'])[0x44]==5 for a in k['levels'][0]['learn'])
  targets.append([row,s['key'],kr,k['key'],1,0x14,parent])
(root/'src/auto_targets.hpp').write_text('#pragma once\nstruct AutoTarget {unsigned skill,key,knowledge,knowledge_key,cap,reason,parent;};\ninline constexpr AutoTarget auto_targets[]={\n'+''.join(' {'+','.join(map(str,t))+'},\n' for t in targets)+'};\n')
(root/'research/element-fix/auto-targets.json').write_text(json.dumps(targets,indent=2))
print('PASS: 162 character skills plus 12 elemental branches; original caps preserved')
