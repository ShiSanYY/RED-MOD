"""Read-only current skill levels; no game calls, writes or debugger attach."""
from live_survey import ROOT,SurveyReader,find_game
from pathlib import Path
import json,struct,hashlib
g=find_game();assert g,'Game not running'
assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()==json.loads((ROOT/'research/host.json').read_text())['sha256']
r=SurveyReader(*g[:3]);rows=[]
try:
 w=r.ptr(g[1]+0x6c2d9f0);u=r.ptr(r.ptr(w+0x30)+0x58);a=r.ptr(u+0xd8)
 k=r.ptr(r.ptr(a+0x68)+0x150);assert r.ptr(k)==g[1]+0x54af200 and r.ptr(k+8)==a
 data=r.ptr(k+0x18);kt=r.ptr(r.ptr(g[1]+0x6c2e2d8)+0x58)
 for sr,sk,kr,kk,cap,reason,parent in json.loads((ROOT/'research/element-fix/auto-targets.json').read_text()):
  lv=struct.unpack('<I',r.read(data+kr*24,4))[0]
  row=dict(skill=sk,knowledge=kr,current=lv,cap=cap)
  if sk==10074:
   p=r.ptr(kt+kr*8);row['definition']=r.read(p,0x140).hex();row['level_record']=r.read(data+kr*24,24).hex()
   levels=r.ptr(p+0x88);count=struct.unpack('<I',r.read(p+0x90,4))[0];assert count==cap
   row['levels']=[]
   for j in range(count):
    lb=r.read(levels+j*0xe8,0xe8);lp,ln,lc=struct.unpack_from('<QII',lb,0x78);assert ln<=lc<=32
    row['levels'].append({'raw':lb.hex(),'learn':[r.read(lp+n*0x58,0x58).hex() for n in range(ln)]})
  rows.append(row)
finally:r.close()
out={'pid':g[0],'read_only':True,'skills':rows};p=ROOT/'research/stall-10074';p.mkdir(exist_ok=True)
(p/'live-levels.json').write_text(json.dumps(out,indent=2))
print(json.dumps({'total':len(rows),'full':sum(x['current']>=x['cap'] for x in rows),'target':next(x for x in rows if x['skill']==10074)},indent=2))
