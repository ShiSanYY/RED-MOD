"""Bounded VM_READ graph around captured helmet components (max 256 KiB)."""
import sys,json,struct,re
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
d=json.loads((ROOT/'research/live-models.json').read_text());g=find_game();assert g and g[0]==d['pid']
q=[(int(x['component']['address'],16),0,x['name']) for x in d['attachments'] if 'component' in x]
seen=set();nodes=[]
while q and len(nodes)<128:
 p,depth,path=q.pop(0)
 if p in seen:continue
 seen.add(p);r=Reader(*g[:3])
 try:raw=r.read(p,512)
 except (OSError,ValueError):continue
 finally:r.close()
 row={'address':hex(p),'depth':depth,'path':path,'raw':raw.hex(),'strings':[],'refs':[]}
 for m in re.finditer(rb'[a-zA-Z_][a-zA-Z0-9_./-]{7,}',raw):row['strings'].append(m.group().decode())
 for off in range(0,512,8):
  val=struct.unpack_from('<Q',raw,off)[0]
  if 0x200000000<val<0x800000000000 and val%8==0:
   row['refs'].append([hex(off),hex(val)])
   if depth<2:q.append((val,depth+1,path+'+'+hex(off)))
 nodes.append(row)
(ROOT/'research/material-graph.json').write_text(json.dumps(nodes,indent=2))
print(json.dumps([{k:v for k,v in n.items() if k!='raw'} for n in nodes if n['depth']==0 or n['strings']],indent=2))
