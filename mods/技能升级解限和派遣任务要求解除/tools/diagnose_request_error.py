"""Read-only native error constants; never executes game code."""
from live_survey import ROOT,SurveyReader,find_game
from code import pe,md,fn
import json,re,struct,datetime
g=find_game();assert g
r=SurveyReader(*g[:3]);rows=[]
try:
 for start in (0x2b27e90,0x208b070,0x2aa6a10):
  a,b=fn(start)
  for i in md.disasm(pe.get_data(a,b-a),a):
   match=re.fullmatch(r'eax, dword ptr \[rip \+ (0x[0-9a-f]+)\]',i.op_str)
   if i.mnemonic=='mov' and match:
    at=i.address+i.size+int(match[1],16)
    value=struct.unpack('<I',r.read(g[1]+at,4))[0]
    rows.append({'instruction':hex(i.address),'global':hex(at),'value':hex(value),'match':value==0xc6cff771})
finally:r.close()
out={'pid':g[0],'time':datetime.datetime.now().isoformat(),'read_only':True,'constants':rows}
p=ROOT/'research/update-0.3.1';p.mkdir(exist_ok=True)
(p/'request-error.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
