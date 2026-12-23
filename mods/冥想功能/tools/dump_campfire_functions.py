"""Bounded static function inspection for 2850 campfire research."""
import bisect,hashlib,json,sys
from pathlib import Path
import pefile
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
ROOT=Path(__file__).resolve().parents[1]
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
if hashlib.sha256(data).hexdigest()!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong build')
pe=pefile.PE(data=data,fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
f=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts=[v[0] for v in f];md=Cs(CS_ARCH_X86,CS_MODE_64)
if not 1<=len(sys.argv[1:])<=16:raise ValueError('Expected 1-16 RVAs')
for arg in sys.argv[1:]:
    region = ':' in arg
    pair = arg.split(':')
    rva=int(pair[0],16);i=bisect.bisect_right(starts,rva)-1
    bounded=i>=0 and f[i][0]<=rva<f[i][1]
    if region:
        if len(pair) != 2:raise ValueError('Expected start:end')
        start,end=rva,int(pair[1],16)
        if not 0 < end-start <= 32768:raise ValueError('Region exceeds bound')
    else:
        start,end=f[i] if bounded else (rva,rva+128)
    rows=[]
    for ins in md.disasm(pe.get_data(start,min(end-start,32768)),start):
        rows.append(f'{ins.address:x} {ins.mnemonic} {ins.op_str}')
        if not region and not bounded and ins.mnemonic in ('ret','jmp','int3'):break
    label=f'region-{start:x}-{end:x}' if region else f'function-{start:x}'
    out=ROOT/f'research/campfire-update/{label}.json'
    out.write_text(json.dumps({'start':hex(start),'end':hex(end),'unwind_boundary':bounded and not region,'explicit_region':region,'instructions':rows},indent=2),encoding='utf8')
    print(hex(start),len(rows),'instructions;',out.name)
