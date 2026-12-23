"""Bounded disassembly and indexed RIP/call reference analysis of project copy."""
from pathlib import Path
import sys, re, struct, bisect, json
import pefile
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
ROOT=Path(__file__).resolve().parents[1]
pe=pefile.PE(str(ROOT/'research/binary/CrimsonDesert.exe'),fast_load=True)
d=pe.OPTIONAL_HEADER.DATA_DIRECTORY[3]
bounds=sorted((a,b) for a,b,_ in struct.iter_unpack('<III',pe.get_data(d.VirtualAddress,d.Size)))
starts=[x[0] for x in bounds]
md=Cs(CS_ARCH_X86,CS_MODE_64)
def fn(at):
 i=bisect.bisect_right(starts,at)-1
 return bounds[i] if i>=0 and at<bounds[i][1] else (at,at+256)
def dump(at):
 a,b=fn(at)
 return '\n'.join(f'{i.address:08x} {i.mnemonic} {i.op_str}' for i in md.disasm(pe.get_data(a,b-a),a))
if __name__=='__main__':
 mode=sys.argv[1];targets=[int(x,0) for x in sys.argv[2:]]
 if mode=='window':
  a,n=targets
  text='\n'.join(f'{i.address:08x} {i.mnemonic} {i.op_str}' for i in md.disasm(pe.get_data(a,n),a))
  (ROOT/f'research/window-{a:x}.txt').write_text(text);print(text)
 elif mode=='dump':
  for t in targets:
   text=dump(t);(ROOT/f'research/code-{t:x}.txt').write_text(text);print(text)
 else:
  section=pe.sections[0];code=section.get_data();base=section.VirtualAddress;out=[]
  pattern=rb'(?=[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....))' if mode=='refs' else rb'(?=\xe8(....))'
  wanted=set(targets)
  for m in re.finditer(pattern,code,re.S):
   at=base+m.start();dest=at+5+struct.unpack('<i',m.group(1))[0]
   if dest in wanted:out.append({'at':hex(at),'target':hex(dest),'function':hex(fn(at)[0])})
  print(json.dumps(out,indent=2));(ROOT/'research/last-refs.json').write_text(json.dumps(out,indent=2))
