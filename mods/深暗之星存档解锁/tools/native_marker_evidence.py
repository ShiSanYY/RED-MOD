"""Extract a small audited native reader fixture from the user's installed game.
Read-only input; outputs belong to this mod's build directory. Never distributed.
"""
from pathlib import Path
import hashlib,struct
EXPECTED='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
def extract(output,game=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')):
 raw=game.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED,'native marker fixture requires audited game 2976'
 pe=struct.unpack_from('<I',raw,0x3c)[0];assert raw[pe:pe+4]==b'PE\0\0'
 count=struct.unpack_from('<H',raw,pe+6)[0];optional=struct.unpack_from('<H',raw,pe+20)[0];sections=pe+24+optional
 rva=0x12946e0;length=854
 for i in range(count):
  section=sections+40*i;size,address,physical,offset=struct.unpack_from('<IIII',raw,section+8)
  if address<=rva and rva+length<=address+physical:
   code=raw[offset+rva-address:offset+rva-address+length];assert hashlib.sha256(code).hexdigest()=='012481b943a71f5d8e34b92a4ae3856bfa05e1338aa73cff84e54c8b92855303';output.write_bytes(code);return
 raise ValueError('native fixture unmapped')
