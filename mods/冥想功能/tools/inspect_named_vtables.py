"""Resolve exact MSVC RTTI class names in the pinned project EXE; no process access."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path
import pefile

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--name',action='append',required=True)
p.add_argument('--prefix',required=True)
a=p.parse_args()
if len(a.name)>8 or not re.fullmatch('[a-z0-9_]{1,48}',a.prefix):raise ValueError('Invalid bounds')
root=Path(__file__).resolve().parents[1]
data=(root/'research/binary_copy/CrimsonDesert.exe').read_bytes()
sha=hashlib.sha256(data).hexdigest()
if sha!='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454':raise ValueError('Wrong pinned EXE')
pe=pefile.PE(data=data,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
sections=[s for s in pe.sections if not s.Characteristics&0x20000000]
def hits(raw,needle):
    at=raw.find(needle)
    while at>=0:
        yield at
        at=raw.find(needle,at+1)
def executable(rva):
    return any(s.Characteristics&0x20000000 and s.VirtualAddress<=rva<s.VirtualAddress+s.Misc_VirtualSize for s in pe.sections)
out=[]
for name in a.name:
    if not re.fullmatch('[A-Za-z0-9_]{1,100}',name):raise ValueError('Exact simple class name required')
    encoded=('.?AV'+name+'@pa@@\0').encode('ascii')
    for at in hits(data,encoded):
        td=pe.get_rva_from_offset(at)-16
        for sec in sections:
            for off in hits(sec.get_data(),struct.pack('<I',td)):
                col=sec.VirtualAddress+off-12
                if col<sec.VirtualAddress:continue
                sig,offset,cd,typ,hier,self_rva=struct.unpack('<6I',pe.get_data(col,24))
                if sig!=1 or self_rva!=col or typ!=td:continue
                for refsec in sections:
                    for roff in hits(refsec.get_data(),struct.pack('<Q',base+col)):
                        table=refsec.VirtualAddress+roff+8
                        if table%8:continue
                        entries=[]
                        for i in range(512):
                            fn=struct.unpack('<Q',pe.get_data(table+i*8,8))[0]-base
                            if not executable(fn):break
                            entries.append({'offset':hex(i*8),'function':hex(fn)})
                        if entries:out.append({'name':name,'table':hex(table),'subobject_offset':offset,'locator':hex(col),'entries':entries})
report={'sha256':sha,'scope':__doc__,'tables':out}
path=root/'research'/(a.prefix+'.json')
path.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'output':str(path),'tables':[{k:v for k,v in t.items() if k!='entries'}|{'methods':len(t['entries'])} for t in out]},indent=2))
