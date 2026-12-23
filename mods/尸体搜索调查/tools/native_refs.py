"""Instruction-verified string xrefs in current on-disk EXE, read-only."""
from pathlib import Path
import re, json, struct, bisect, hashlib
import pefile, capstone
OUT=Path(__file__).resolve().parents[1]/'research'
b=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
pe=pefile.PE(data=b,fast_load=True); pe.parse_data_directories(directories=[3])
base=pe.OPTIONAL_HEADER.ImageBase
terms=[b'SearchDeadbody',b'Dead_Loot',b'IsLootable',b'HasLootItem',b'OnSuccessLooting',b'Actor[%lld/%lld/%S]processLootingDrop ',b'_canLootableDeadBody',b'_isLootableDeadBody']
targets={}
for term in terms:
 for m in re.finditer(re.escape(term)+b'\0',b):
  if m.start() and b[m.start()-1]!=0: continue
  targets[pe.get_rva_from_offset(m.start())]=term.decode()
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts=[x[0] for x in bounds]; visited=set(); hits=[]; listings=[]
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
for sec in pe.sections:
 if not sec.Characteristics&0x20000000:continue
 for m in re.finditer(rb'(?=[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....))',sec.get_data(),re.S):
  at=sec.VirtualAddress+m.start(); target=at+5+struct.unpack('<i',m.group(1))[0]
  if target not in targets:continue
  ix=bisect.bisect_right(starts,at)-1
  if ix<0:continue
  begin,end=bounds[ix]
  if not begin<=at<end or end-begin>65536 or begin in visited:continue
  visited.add(begin)
  code=pe.get_data(begin,end-begin)
  insns=list(md.disasm(code,base+begin)); refs=[]
  for ins in insns:
   for op in ins.operands:
    if op.type==capstone.CS_OP_MEM and op.mem.base==capstone.x86_const.X86_REG_RIP:
     dest=ins.address+ins.size+op.mem.disp-base
     if dest in targets: refs.append({'at':hex(ins.address-base),'string':targets[dest]})
  if refs:
   hits.append({'begin':hex(begin),'end':hex(end),'sha256':hashlib.sha256(code).hexdigest(),'refs':refs})
   (OUT/'native').mkdir(exist_ok=True);(OUT/'native'/f'{begin:x}.bin').write_bytes(code)
   listings.append('\nFUNCTION '+hex(begin)+' '+json.dumps(refs))
   listings.extend(f'{i.address-base:08x} {i.mnemonic} {i.op_str}' for i in insns)
(OUT/'native-refs.json').write_text(json.dumps({'exe_sha256':hashlib.sha256(b).hexdigest(),'targets':{hex(k):v for k,v in targets.items()},'functions':hits},indent=2),encoding='utf8')
(OUT/'native-refs.txt').write_text('\n'.join(listings),encoding='utf8')
print(json.dumps(hits,indent=2))
