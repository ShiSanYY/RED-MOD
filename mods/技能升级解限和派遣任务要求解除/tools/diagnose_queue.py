from live_survey import ROOT,SurveyReader,find_game
from memory_readonly import snapshot,ModuleEntry,K
import ctypes as c,json,struct,pefile
g=find_game();assert g;r=SurveyReader(*g[:3]);h=snapshot(0x18,g[0]);e=ModuleEntry();e.size=c.sizeof(e)
try:
 ok=K.Module32FirstW(h,c.byref(e));module=None
 while ok:
  if e.name.lower()=='jineng.asi':module=(int(e.base),e.path);break
  ok=K.Module32NextW(h,c.byref(e))
 assert module
 pe=pefile.PE(module[1]);sec=next(s for s in pe.sections if s.Name.startswith(b'.data'))
 b=r.read(module[0]+sec.VirtualAddress,sec.Misc_VirtualSize)
 # Queue actor sits after 174 bool flags; its following fields are clocks/cursor/pending.
 candidates=[]
 for off in range(176,len(b)-48,8):
  actor,ready,sent,cursor,pending=struct.unpack_from('<5Q',b,off)
  if 0x10000<actor<0x800000000000 and pending<=174 and 0<ready<2**48 and all(x in (0,1) for x in b[off-176:off-2]):
   candidates.append({'offset':hex(sec.VirtualAddress+off),'actor':hex(actor),'ready':ready,'sent':sent,'cursor':cursor,'pending':pending,'failed':[i for i,x in enumerate(b[off-176:off-2]) if x]})
 w=r.ptr(g[1]+0x6c2d9f0);user=r.ptr(r.ptr(w+0x30)+0x58);actor=r.ptr(user+0xd8)
 out={'pid':g[0],'module':module[1],'current_actor':hex(actor),'queue_candidates':candidates}
 (ROOT/'research/update-0.3.0/queue.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
finally:K.CloseHandle(h);r.close()
