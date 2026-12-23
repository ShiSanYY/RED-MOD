"""Static candidate discovery only; these field names do not establish an API."""
from pathlib import Path
import bisect
import hashlib
import json
import re
import struct
import sys
import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/speed-effects-2850'
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
sha=hashlib.sha256(data).hexdigest()
if sha!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong executable')
pe=pefile.PE(data=data,fast_load=True);pe.parse_data_directories(directories=[3])
base=pe.OPTIONAL_HEADER.ImageBase
names=['_simulationSpeed','_globalTimeScale','_timeScale','_effectTime','_useGlobalTime','_playSpeed']
targets={}
for value in sys.argv[1:]:targets[int(value,0)]=value
for name in names:
    for match in re.finditer(re.escape(name.encode()+b'\0'),data):
        targets[pe.get_rva_from_offset(match.start())]=name
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts=[x[0] for x in bounds]
engine=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
decoded={};refs=[]
pattern=re.compile(rb'[\x40-\x4f]?[\x8d\x8b][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....',re.S)
for section in pe.sections:
    if not section.Characteristics&0x20000000:continue
    for match in pattern.finditer(section.get_data()):
        rva=section.VirtualAddress+match.start()
        target=rva+len(match.group())+struct.unpack_from('<i',match.group(),len(match.group())-4)[0]
        if target not in targets:continue
        i=bisect.bisect_right(starts,rva)-1
        bound=bounds[i] if i>=0 and rva<bounds[i][1] else None
        verified=False
        if bound and bound[1]-bound[0]<=32768:
            if bound not in decoded:decoded[bound]={x.address-base for x in engine.disasm(pe.get_data(bound[0],bound[1]-bound[0]),base+bound[0])}
            verified=rva in decoded[bound]
        refs.append({'name':targets[target],'at':hex(rva),'target':hex(target),
                     'function':hex(bound[0]) if bound else None,'boundary_verified':verified})
(OUT/('time-field-references.json' if len(sys.argv)==1 else 'time-address-references.json')).write_text(json.dumps({'sha256':sha,'string_candidates':{hex(k):v for k,v in targets.items()},'references':refs},indent=2),encoding='utf8')
print(json.dumps([r for r in refs if r['boundary_verified']],indent=2))
