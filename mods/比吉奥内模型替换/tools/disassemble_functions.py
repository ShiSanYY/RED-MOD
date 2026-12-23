"""Read-only, SHA-gated function listing with RIP strings and constants."""
import sys,struct,bisect,hashlib,re
from pathlib import Path
import pefile,capstone
ROOT=Path(__file__).resolve().parents[1]
p=pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe',fast_load=True)
assert hashlib.sha256(p.__data__).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
dd=p.OPTIONAL_HEADER.DATA_DIRECTORY[3];rows=list(struct.iter_unpack('<III',p.get_data(dd.VirtualAddress,dd.Size)));beg=[x[0] for x in rows]
cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);out=[];seen=set()
for arg in sys.argv[2:]:
 at=int(arg,16);a,b,_=rows[bisect.bisect_right(beg,at)-1]
 if not a<=at<b:
  out.append(f'NO UNWIND RANGE {at:x}');continue
 if a in seen:continue
 seen.add(a);out.append(f'FUNCTION {a:x} size {b-a:x}')
 for x in cs.disasm(p.get_data(a,b-a),a):
  l=f'{x.address:x}: {x.mnemonic} {x.op_str}'
  m=re.search(r'\[rip \+ (0x[0-9a-f]+)',x.op_str)
  if m:
   addr=x.address+x.size+int(m[1],16);raw=p.get_data(addr,100);v=raw.split(b'\0',1)[0]
   if v and all(32<=c<127 for c in v):l+=' ; '+v.decode()
   elif x.mnemonic.startswith('v') and len(raw)>=4:l+=f' ; {addr:x} float={struct.unpack_from("<f",raw)[0]}'
  out.append(l)
dest=(ROOT/'research'/sys.argv[1]).resolve();assert dest.is_relative_to((ROOT/'research').resolve())
dest.write_text('\n'.join(out));print('\n'.join(l for l in out if l.startswith('FUNCTION')))
