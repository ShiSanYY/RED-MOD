"""Read native code/RTTI/field-name evidence; never executes game code."""
from pathlib import Path
import sys,json,hashlib,re,struct,bisect
sys.dont_write_bytecode=True
import pefile,capstone
MOD=Path(__file__).resolve().parents[1];OUT=MOD/'research/native-2976/code';OUT.mkdir(parents=True,exist_ok=True)
raw=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
text=pe.get_section_by_rva(0x21c0990);code=text.get_data()
d=pe.OPTIONAL_HEADER.DATA_DIRECTORY[3];pd=pe.get_data(d.VirtualAddress,d.Size)
funcs=sorted(struct.iter_unpack('<III',pd[:len(pd)//12*12]));starts=[a for a,b,c in funcs]
def bounds(rva):
 i=bisect.bisect_right(starts,rva)-1
 return funcs[i][:2] if i>=0 and funcs[i][0]<=rva<funcs[i][1] else (rva,rva+256)
def dump(rva):
 a,b=bounds(rva);assert 0<b-a<128000
 blob=pe.get_data(a,b-a);(OUT/f'{a:x}.bin').write_bytes(blob);lines=[]
 for ins in md.disasm(blob,base+a):
  line=f'{ins.address-base:08x} {ins.bytes.hex()} {ins.mnemonic} {ins.op_str}'
  for op in ins.operands:
   if op.type==capstone.CS_OP_MEM and op.mem.base==capstone.x86_const.X86_REG_RIP:
    target=ins.address+ins.size+op.mem.disp-base
    if 0<=target<pe.OPTIONAL_HEADER.SizeOfImage:
     s=pe.get_data(target,160).split(b'\0')[0]
     if len(s)>4 and all(32<=c<127 for c in s):line+=' ; '+s.decode()
  lines.append(line)
 (OUT/f'{a:x}.txt').write_text('\n'.join(lines),encoding='utf8');return {'start':hex(a),'end':hex(b),'size':len(blob),'sha256':hashlib.sha256(blob).hexdigest()}
def leas():
 for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....',code,re.DOTALL):
  r=text.VirtualAddress+m.start();yield r,r+7+struct.unpack_from('<i',m.group(),3)[0]
LEAS=list(leas())
def fields():
 result=[]
 for field in ('_callMercenaryCoolTime','_callMercenarySpawnDuration','_regenStat','_regenerateStatusInfoList','_statList_DataDefinedRegenarate','_constantRecoveryVelocity','_maxMoveSpeed','_maxSpeed','_isRegen','_applySkillData','_buffLevelList','_statBuffList','_statType','_staticStatType','_regenerateType','_statusIndexXXXXX','_defaultStat','_maxStat','_minStat','_statList'):
  for m in re.finditer(re.escape(field.encode()),raw):
   begin=raw.rfind(b'\0',max(0,m.start()-100),m.start())+1;end=raw.find(b'\0',m.end());msg=raw[begin:end]
   if b'\xec' not in msg or len(msg)>250:continue
   r=pe.get_rva_from_offset(begin);refs=[]
   for site,target in LEAS:
    if target!=r:continue
    f=dump(site);before=list(md.disasm(pe.get_data(site-64,71),base+site-64))
    refs.append({'lea_rva':hex(site),'function':f,'before':[{'rva':hex(i.address-base),'bytes':i.bytes.hex(),'asm':i.mnemonic+' '+i.op_str} for i in before]})
   if refs:result.append({'field':field,'message':msg.decode('utf8','replace'),'rva':hex(r),'refs':refs})
 (OUT.parent/'FIELD-LOADERS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 for x in result:print(x['field'],x['message'],[(r['lea_rva'],r['function']['start']) for r in x['refs']])
def rtti(name):
 key=b'.?AV'+name.encode()+b'@pa@@\0';hits=list(re.finditer(re.escape(key),raw));assert len(hits)==1,(name,len(hits))
 td=pe.get_rva_from_offset(hits[0].start())-16;cols=[]
 for m in re.finditer(re.escape(struct.pack('<I',td)),raw):
  off=m.start()-12
  if off<0 or raw[off:off+4]!=b'\x01\0\0\0':continue
  r=pe.get_rva_from_offset(off)
  if struct.unpack_from('<I',raw,off+20)[0]==r:cols.append(r)
 tables=[]
 for col in cols:
  for m in re.finditer(re.escape(struct.pack('<Q',base+col)),raw):
   vt=pe.get_rva_from_offset(m.start())+8;slots=[]
   for slot in range(160):
    target=struct.unpack('<Q',pe.get_data(vt+8*slot,8))[0]-base
    if not text.VirtualAddress<=target<text.VirtualAddress+text.Misc_VirtualSize:break
    slots.append({'slot':slot,'rva':hex(target),'native':dump(target)})
   tables.append({'vtable_rva':hex(vt),'col':hex(col),'slots':slots})
 out={'class':name,'type_descriptor_rva':hex(td),'vtables':tables}
 (OUT.parent/(re.sub(r'[<>:"/\\|?*]', '_', name)+'.json')).write_text(json.dumps(out,indent=2),encoding='utf8')
 print(name,[(t['vtable_rva'],[(s['slot'],s['rva']) for s in t['slots']]) for t in tables])
if __name__=='__main__':
 for arg in sys.argv[1:]:
  if arg=='fields':fields()
  elif arg.startswith('0x'):print(arg,dump(int(arg,16)))
  else:rtti(arg)
