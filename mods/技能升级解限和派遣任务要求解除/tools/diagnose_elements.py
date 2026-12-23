"""Read-only elemental subskill and controlled-character knowledge survey."""
from live_survey import ROOT,SurveyReader,find_game
import json,struct,hashlib
from pathlib import Path
g=find_game();assert g
assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()==json.loads((ROOT/'research/host.json').read_text())['sha256']
r=SurveyReader(*g[:3]);report={'read_only':True,'pid':g[0],'knowledge':[],'actors':[]}
try:
 table=r.ptr(g[1]+0x6c2e2d8);array=r.ptr(table+0x58)
 for row in [4700,4701,4702,4703,4704,4787,4788,4789,4790,4791,4873,4874,4875,4876,4877]:
  root=r.ptr(array+8*row);b=r.read(root,0x140);lp,ln,lc=struct.unpack_from('<QII',b,0x88);assert ln<=lc<100
  entry={'row':row,'key':struct.unpack_from('<I',b)[0],'raw':b.hex(),'levels':[]}
  for i in range(ln):
   lb=r.read(lp+i*0xe8,0xe8);ap,an,ac=struct.unpack_from('<QII',lb,0x78);assert an<=ac<100
   level={'raw':lb.hex(),'learn':[]}
   for j in range(an):
    ab=r.read(ap+j*0x58,0x58);a={'raw':ab.hex(),'lists':{}}
    for off,stride in [(0,40),(0x10,16),(0x20,8),(0x30,8)]:
     vp,vn,vc=struct.unpack_from('<QII',ab,off);assert vn<=vc<1000
     if vn:a['lists'][hex(off)]=r.read(vp,vn*stride).hex()
    level['learn'].append(a)
   entry['levels'].append(level)
  report['knowledge'].append(entry)
 world=r.ptr(g[1]+0x6c2d9f0);manager=r.ptr(world+0x30);user=r.ptr(manager+0x58);actor=r.ptr(user+0xd8)
 for who,ptr in [('user',user),('controlled',actor)]:
  record={'who':who,'address':hex(ptr)}
  try:
   comps=r.ptr(ptr+0x68);component=r.ptr(comps+0x150);record['component']=r.rtti(component)
   data=r.ptr(component+0x18);record['levels']={str(e['row']):r.read(data+e['row']*24,24).hex() for e in report['knowledge']}
  except (OSError,ValueError) as ex:record['error']=str(ex)
  report['actors'].append(record)
finally:r.close()
out=ROOT/'research/element-fix';out.mkdir(exist_ok=True)
(out/'live-elements.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report['actors'],indent=2))
