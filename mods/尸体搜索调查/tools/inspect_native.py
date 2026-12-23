"""Bounded read-only disassembly of current EXE; never executes game code."""
from pathlib import Path
import sys,json,hashlib
import capstone,pefile
OUT=Path(__file__).resolve().parents[1]/'research/restore-native';OUT.mkdir(exist_ok=True)
b=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(b).hexdigest()=='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
pe=pefile.PE(data=b,fast_load=True);pe.parse_data_directories(directories=[3]);base=pe.OPTIONAL_HEADER.ImageBase
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
for arg in sys.argv[1:]:
 addr=int(arg,0);entry=next((e.struct for e in pe.DIRECTORY_ENTRY_EXCEPTION if e.struct.BeginAddress<=addr<e.struct.EndAddress),None)
 start,end=(entry.BeginAddress,entry.EndAddress) if entry else (addr,addr+256)
 assert end-start<=100000
 data=pe.get_data(start,end-start);(OUT/f'{start:x}.bin').write_bytes(data);lines=[]
 for i in md.disasm(data,base+start):
  line=f'{i.address-base:08x} {i.mnemonic} {i.op_str}'
  for op in i.operands:
   if op.type==capstone.CS_OP_MEM and op.mem.base==capstone.x86_const.X86_REG_RIP:
    target=i.address+i.size+op.mem.disp-base
    if 0<=target<pe.OPTIONAL_HEADER.SizeOfImage:
     s=pe.get_data(target,180).split(b'\0')[0]
     if len(s)>4 and all(32<=c<127 for c in s):line+=' ; '+s.decode()
  lines.append(line)
  if not entry and i.mnemonic in ('ret','jmp'):break
 (OUT/f'{start:x}.txt').write_text('\n'.join(lines),encoding='utf8')
 print(hex(addr),hex(start),len(data),len(lines))
