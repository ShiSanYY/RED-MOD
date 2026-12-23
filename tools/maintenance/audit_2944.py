"""Read-only 2850 -> 2944 inventory. Matches are evidence, not release approval."""
from pathlib import Path
import sys, json, hashlib, re, struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64, CS_GRP_CALL, CS_GRP_JUMP
from capstone.x86 import X86_OP_MEM, X86_REG_RIP
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'research/update-2944'; OUT.mkdir(parents=True,exist_ok=True)
OLD=ROOT/'mods/技能升级解限和派遣任务要求解除/research/binary/CrimsonDesert.exe'
NEW=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
SPECS={
 '滑翔弓模型闪现修复':('patch-coordination-1.0.1',['runtime.cpp']),
 '火枪免装弹':('mounted-entry-1.0.6',['firearm_release.cpp','native_bridge.S']),
 '冥想功能':('placement-1.7.15',['release_runtime.cpp','sequence_npc_scale_thunk.S']),
 '取消收武器警惕状态':('patch-coordination-1.0.2',['sheathed_alert.cpp','native_bridge.S']),
 '提灯按需显示':('patch-coordination-1.0.1',['runtime.cpp']),
 '无限生存与风雨项链零冷却':('ini-name-1.0.6',['dmm_bootstrap.cpp','dmm_resources.cpp','dmm_protection.cpp']),
 '猫猫':('equipment-toggle',['runtime.cpp']),
 '技能升级解限和派遣任务要求解除':('', ['runtime.cpp']),
 '马上武器安放':('', ['runtime.cpp']),
 '比吉奥内模型替换':('hand-event-0.6.5',['runtime.cpp']),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,obj):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def sources(mod,folder,entries):
 base=ROOT/'mods'/mod/'src'/folder
 todo=[base/e for e in entries];found={}
 while todo:
  p=todo.pop().resolve()
  if p in found:continue
  if not p.exists():continue
  s=p.read_text('utf-8-sig');found[p]=s
  for inc in re.findall(r'^\s*#include\s+"([^"]+)"',s,re.M):
   for q in (p.parent/inc,base/inc,base/'vendor'/inc,ROOT/'mods/提灯按需显示/src/vendor'/inc):
    if q.is_file():todo.append(q);break
 return found
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 codes=[(s.VirtualAddress,s.get_data()) for s in new.sections if s.Characteristics&0x20000000]
 allsrc={n:sources(n,*spec) for n,spec in SPECS.items()}
 uses={n:sorted({int(v,16) for s in src.values() for v in re.findall(r'\b0x([0-9a-fA-F]{5,8})\b',s) if 0x1000<=int(v,16)<old.OPTIONAL_HEADER.SizeOfImage}) for n,src in allsrc.items()}
 save(OUT/'inventory.json',{'old_exe':str(OLD),'old_sha256':sha(OLD.read_bytes()),'new_sha256':sha(NEW.read_bytes()),'old_image_size':old.OPTIONAL_HEADER.SizeOfImage,'new_image_size':new.OPTIONAL_HEADER.SizeOfImage,'sources':{n:{str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in src} for n,src in allsrc.items()},'references':{n:list(map(hex,v)) for n,v in uses.items()}})
 results={}
 for rva in sorted(set().union(*map(set,uses.values()))):
  sec=old.get_section_by_rva(rva)
  if not sec or not sec.Characteristics&0x20000000:continue
  data=old.get_data(rva,180);buf=bytearray();mask=set()
  for ins in md.disasm(data,rva):
   pos=len(buf);buf.extend(ins.bytes)
   if any(op.type==X86_OP_MEM and op.mem.base==X86_REG_RIP for op in ins.operands):mask.update(range(pos+ins.disp_offset,pos+ins.disp_offset+ins.disp_size))
   if ins.group(CS_GRP_CALL) or ins.group(CS_GRP_JUMP):mask.update(range(pos+ins.imm_offset,pos+ins.imm_offset+ins.imm_size))
   if len(buf)>=96:break
  hits=[]
  if len(buf)>=64:
   pattern=b''.join(b'.' if i in mask else re.escape(bytes([b])) for i,b in enumerate(buf))
   for cr,code in codes:
    for m in re.finditer(pattern,code,re.S):
     hits.append(hex(cr+m.start()))
     if len(hits)>32:break
  results[hex(rva)]={'candidates':hits,'bytes':len(buf),'old_prefix':data[:24].hex()}
  if len(results)%25==0:print('code sites',len(results),flush=True);save(OUT/'code-map.json',results)
 save(OUT/'code-map.json',results)
 print('code',len(results),'unique',sum(len(v['candidates'])==1 for v in results.values()),flush=True)
if __name__=='__main__':main()
