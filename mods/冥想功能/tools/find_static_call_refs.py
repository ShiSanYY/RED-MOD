"""Find direct E8 calls (optionally E9 jumps), pinned EXE only.

Boundary verification uses unwind segments and may be unavailable for thunks.
"""
import argparse
import bisect
import hashlib
import json
import re
import struct
from pathlib import Path
import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--rva', action='append', type=lambda v:int(v,0), required=True)
parser.add_argument('--prefix', required=True)
parser.add_argument('--include-jumps', action='store_true')
parser.add_argument('--campfire-2850', action='store_true', help='Read current 2850 EXE; save only in campfire research')
args = parser.parse_args()
if len(args.rva)>8 or not re.fullmatch('[a-z0-9_]{1,48}',args.prefix):
    raise ValueError('Invalid limits')
data = (Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe') if args.campfire_2850 else ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
expected = 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e' if args.campfire_2850 else json.loads((ROOT/'research/executable_inspection.json').read_text())['sha256']
if hashlib.sha256(data).hexdigest()!=expected:
    raise ValueError('Pinned EXE differs')
pe = pefile.PE(data=data,fast_load=True)
pe.parse_data_directories(directories=[3])
bounds = sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts = [a for a,b in bounds]
engine = capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
decoded, refs = {}, []
for section in pe.sections:
    if not section.Characteristics & 0x20000000: continue
    raw = section.get_data()
    for candidate in re.finditer(b'[\xe8\xe9]' if args.include_jumps else b'\xe8',raw):
        offset = candidate.start()
        if offset+5>len(raw): continue
        at = section.VirtualAddress+offset
        target = at+5+struct.unpack_from('<i',raw,offset+1)[0]
        if target not in args.rva: continue
        i = bisect.bisect_right(starts,at)-1
        bound = bounds[i] if i>=0 and at<bounds[i][1] else None
        verified = False
        if bound and bound[1]-bound[0]<=32768:
            if bound not in decoded:
                decoded[bound]={ins.address:ins.mnemonic for ins in engine.disasm(pe.get_data(bound[0],bound[1]-bound[0]),bound[0])}
            verified = decoded[bound].get(at)==('call' if raw[offset]==0xe8 else 'jmp')
        refs.append({'at':hex(at),'target':hex(target),
                     'kind':'call' if raw[offset]==0xe8 else 'jmp',
                     'unwind_segment':hex(bound[0]) if bound else None,'boundary_verified':verified})
report={'sha256':expected,'scope':__doc__+' Not exhaustive; indirect calls omitted.', 'references':refs}
folder=ROOT/'research/campfire-update' if args.campfire_2850 else ROOT/'research'
folder.mkdir(parents=True,exist_ok=True)
(folder/(args.prefix+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
