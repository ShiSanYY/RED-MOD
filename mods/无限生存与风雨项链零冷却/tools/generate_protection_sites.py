"""Pin exact original instruction bytes from the verified private EXE copy."""
import hashlib,json
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1]
raw=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
p=pefile.PE(data=raw,fast_load=True)
sites=[(0x1718145,5),(0x1703745,8),(0x234eb40,5),(0x234ec10,5),(0x171e4c0,5)]
rows=[{'rva':hex(r),'bytes':p.get_data(r,n).hex()} for r,n in sites]
text='#pragma once\n#include <cstdint>\nnamespace survival {\nstruct ProtectionSite {std::uintptr_t rva;unsigned size;unsigned char bytes[16];};\ninline constexpr ProtectionSite protection_sites[]={\n'
for row in rows:
 b=bytes.fromhex(row['bytes']);text+='{'+row['rva']+','+str(len(b))+',{'+','.join(hex(x) for x in b)+'}},\n'
text+='};\n}\n'
(ROOT/'src/protection_sites.hpp').write_text(text,encoding='utf-8')
(ROOT/'research/protection_sites.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print(json.dumps(rows))
