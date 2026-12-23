"""Bounded static RIP/direct-call reference report on verified game image."""
from pathlib import Path
import sys,struct,re,hashlib
import pefile,capstone
ROOT=Path(__file__).resolve().parents[1]
pe=pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe',fast_load=True)
assert hashlib.sha256(pe.__data__).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
s=pe.sections[0];data=s.get_data();base=s.VirtualAddress
targets={int(a,16) for a in sys.argv[1:]};cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
hits=[]
for m in re.finditer(rb'[\x48\x4c][\x8b\x8d][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....',data,re.S):
 at=m.start();target=base+at+7+struct.unpack_from('<i',data,at+3)[0]
 if target in targets:hits.append((base+at,target))
for m in re.finditer(rb'[\xe8\xe9]....',data,re.S):
 at=m.start();target=base+at+5+struct.unpack_from('<i',data,at+1)[0]
 if target in targets:hits.append((base+at,target))
lines=[]
for at,target in sorted(hits):
 lines.append('\nREFERENCE '+hex(at)+' -> '+hex(target))
 lines.extend(f'{x.address:x}: {x.mnemonic} {x.op_str}' for x in cs.disasm(pe.get_data(at,0x70),at))
out=ROOT/'research'/('xref-'+'-'.join(hex(t) for t in sorted(targets))+'.txt');out.write_text('\n'.join(lines))
print('references',len(hits),'report',out.name);print('\n'.join(hex(a)+' -> '+hex(t) for a,t in hits))
