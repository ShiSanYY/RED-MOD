from live_survey import ROOT,SurveyReader,find_game
import json,struct
g=find_game();assert g,'Game not running'
r=SurveyReader(*g[:3]);out={'pid':g[0],'read_only':True,'skills':[]}
try:
 w=r.ptr(g[1]+0x6c2d9f0);u=r.ptr(r.ptr(w+0x30)+0x58);a=r.ptr(u+0xd8)
 k=r.ptr(r.ptr(a+0x68)+0x150);assert r.ptr(k)==g[1]+0x54af200
 data=r.ptr(k+0x18)
 for sr,sk,kr,kk,cap,reason,parent in json.loads((ROOT/'research/element-fix/auto-targets.json').read_text()):
  lv=struct.unpack('<I',r.read(data+kr*24,4))[0]
  out['skills'].append(dict(skill=sk,row=sr,knowledge=kr,key=kk,current=lv,cap=cap))
finally:r.close()
p=ROOT/'research/update-0.3.0';p.mkdir(exist_ok=True)
(p/'remaining.json').write_text(json.dumps(out,indent=2))
print(json.dumps([x for x in out['skills'] if x['current']<x['cap']],indent=2))
