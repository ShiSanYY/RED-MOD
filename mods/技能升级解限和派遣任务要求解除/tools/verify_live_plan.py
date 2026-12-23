"""Validate all proposed writes with read-only process access. Does not apply them."""
from live_survey import ROOT,SurveyReader,find_game
import json,struct,hashlib
from pathlib import Path
def main():
 plan=json.loads((ROOT/'research/patch-plan.json').read_text());g=find_game();assert g
 assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()==plan['host_sha256']
 r=SurveyReader(*g[:3]);checks=[]
 try:
  def uint(p):return struct.unpack('<I',r.read(p,4))[0]
  def vec(p,index,count,stride):
   a,n,c=struct.unpack('<QII',r.read(p,16));assert n==count and index<n<=c<10000
   return a+index*stride
  for s in plan['patches']:
   k=s['kind'];table=r.ptr(g[1]+[0x6c3bd18,0x6c2e2d8,0x6c30308][k]);assert uint(table+8)==[31,6713,1119][k]
   root=r.ptr(r.ptr(table+0x58)+8*s['row']);assert uint(root)==s['key']
   child=vec(root+[0x58,0x88,0xa0][k],s['outer'],s['outer_count'],[0x98,0xe8,0x120][k])
   if k==1:child=vec(child+0x78,s['inner'],s['inner_count'],0x58)
   at=child+s['offset'];actual=int.from_bytes(r.read(at,s['width']),'little');assert actual==s['old'],(s,actual)
   checks.append({'address':hex(at),'old':actual,'width':s['width']})
  assert len({(x['address'],x['width']) for x in checks})==len(checks)
  report={'status':'all proposed edits match live baseline; no writes performed','count':len(checks),'pid':g[0],'bytes_read':r.bytes_read,'plan_sha256':hashlib.sha256((ROOT/'research/patch-plan.json').read_bytes()).hexdigest(),'checks':checks}
  (ROOT/'research/live-preflight.json').write_text(json.dumps(report,indent=2))
  print('PASS:',len(checks),'unique targets match live baseline; PROCESS_VM_READ only')
 finally:r.close()
if __name__=='__main__':main()
