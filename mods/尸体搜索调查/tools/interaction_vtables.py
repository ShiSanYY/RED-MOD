"""Recover selected RTTI method tables, save bounded native method evidence."""
from pathlib import Path
import struct,re,json,bisect,hashlib
import pefile,capstone
OUT=Path(__file__).resolve().parents[1]/'research'
b=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
pe=pefile.PE(data=b,fast_load=True);pe.parse_data_directories(directories=[3]);base=pe.OPTIONAL_HEADER.ImageBase
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION);starts=[x[0] for x in bounds]
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
def code(rva):return any(s.Characteristics&0x20000000 and s.VirtualAddress<=rva<s.VirtualAddress+s.Misc_VirtualSize for s in pe.sections)
found=[];listing=[];saved=set()
for name in ('ClientCatchActorComponent','ClientInteractionActorComponent','ClientLootActorComponent'):
 for match in re.finditer(re.escape(('.?AV'+name+'@pa@@\0').encode()),b):
  descriptor=pe.get_rva_from_offset(match.start())-16
  for ref in re.finditer(re.escape(struct.pack('<I',descriptor)),b):
   at=ref.start()-12
   if at<0:continue
   sig,off,cd,typ,cls,self_rva=struct.unpack_from('<6I',b,at)
   if sig!=1 or self_rva!=pe.get_rva_from_offset(at):continue
   for v in re.finditer(re.escape(struct.pack('<Q',base+self_rva)),b):
    table=pe.get_rva_from_offset(v.start())+8;methods=[]
    for slot in range(24):
     target=struct.unpack('<Q',pe.get_data(table+slot*8,8))[0]-base
     if not code(target):break
     methods.append({'slot':hex(slot*8),'rva':hex(target)})
     if target in saved:continue
     ix=bisect.bisect_right(starts,target)-1
     if ix<0:continue
     begin,end=bounds[ix]
     if begin!=target or end-begin>16000:continue
     data=pe.get_data(begin,end-begin); saved.add(target)
     (OUT/'native'/f'{begin:x}.bin').write_bytes(data)
     listing.append('\n'+name+' slot '+hex(slot*8)+' FUNCTION '+hex(begin))
     listing.extend(f'{i.address-base:08x} {i.mnemonic} {i.op_str}' for i in md.disasm(data,base+begin))
    found.append({'name':name,'vtable':hex(table),'offset':off,'methods':methods})
(OUT/'interaction-vtables.json').write_text(json.dumps(found,indent=2),encoding='utf8')
(OUT/'interaction-methods.txt').write_text('\n'.join(listing),encoding='utf8')
print(json.dumps(found,indent=2))
