"""Bounded RIP-relative LEA/MOV address references in the pinned local EXE."""
import argparse
import bisect
import hashlib
import json
import re
import struct
from pathlib import Path
import capstone
import pefile
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--rva',type=lambda x:int(x,0),action='append',required=True)
parser.add_argument('--prefix',required=True)
args=parser.parse_args()
if len(args.rva)>8 or not re.fullmatch('[a-z0-9_]{1,48}',args.prefix):raise ValueError('Invalid limits')
data=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
expected=json.loads((ROOT/'research/executable_inspection.json').read_text())['sha256']
if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('EXE changed')
pe=pefile.PE(data=data,fast_load=True);pe.parse_data_directories(directories=[3])
base=pe.OPTIONAL_HEADER.ImageBase
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts=[a for a,b in bounds]
engine=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
decoded={};refs=[]
# Interned UI event identifiers are often loaded as DWORDs without REX.W.
# Include those encodings and R8D..R15D, then validate instruction boundaries
# against unwind segments as before.
pattern=re.compile(rb'[\x40-\x4f]?[\x8d\x8b][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....',re.S)
for section in pe.sections:
    if not section.Characteristics&0x20000000:continue
    for match in pattern.finditer(section.get_data()):
        rva=section.VirtualAddress+match.start()
        target=rva+len(match.group())+struct.unpack_from('<i',match.group(),len(match.group())-4)[0]
        if target not in args.rva:continue
        i=bisect.bisect_right(starts,rva)-1
        bound=bounds[i] if i>=0 and rva<bounds[i][1] else None
        verified=False
        if bound and bound[1]-bound[0]<=32768:
            if bound not in decoded:
                decoded[bound]={x.address-base for x in engine.disasm(pe.get_data(bound[0],bound[1]-bound[0]),base+bound[0])}
            verified=rva in decoded[bound]
        refs.append({'at':hex(rva),'target':hex(target),'unwind_segment':hex(bound[0]) if bound else None,'boundary_verified':verified})
out={'sha256':expected,'scope':__doc__+' Unwind segments may not be full functions; not exhaustive.', 'references':refs}
(ROOT/'research'/(args.prefix+'.json')).write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
