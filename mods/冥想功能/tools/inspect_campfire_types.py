"""Static RTTI/vtable/constructor leads; no native invocation."""
import bisect
import hashlib
import json
import re
import struct
import argparse
from pathlib import Path
import pefile
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/campfire-update'
names=('CreateServerActorDesc_InstantGimmick','TrocTrCharacterPresetSpawnGimmickByCheatReq',
       'ClientGimmickSpawnDataComponent')
parser=argparse.ArgumentParser()
parser.add_argument('--name',action='append')
parser.add_argument('--output',default='native-types')
parser.add_argument('--tables-only',action='store_true')
parser.add_argument('--contains',help='Discover simple RTTI type names containing this text')
args=parser.parse_args()
if not re.fullmatch('[a-z0-9-]{1,64}',args.output):raise ValueError('Invalid report name')
if args.name:
    if len(args.name)>8:raise ValueError('Too many types')
    names=tuple(args.name)
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
if hashlib.sha256(data).hexdigest()!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong build')
if args.contains:
    names=tuple(sorted({m.group(1).decode('ascii') for m in re.finditer(rb'\.\?AV([A-Za-z0-9_]{1,120})@pa@@\x00',data) if args.contains.encode('ascii') in m.group(1)}))
    if len(names)>64:raise ValueError('Narrow the RTTI search')
pe=pefile.PE(data=data,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
funcs=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts=[f[0] for f in funcs];md=Cs(CS_ARCH_X86,CS_MODE_64)
noncode=[s for s in pe.sections if not s.Characteristics&0x20000000]
def hits(buf,needle):
    i=buf.find(needle)
    while i>=0:
        yield i;i=buf.find(needle,i+1)
tables=[]
for name in names:
    for at in hits(data,('.?AV'+name+'@pa@@\0').encode()):
        typ=pe.get_rva_from_offset(at)-16
        for sec in noncode:
            for off in hits(sec.get_data(),struct.pack('<I',typ)):
                col=sec.VirtualAddress+off-12
                if col<sec.VirtualAddress:continue
                sig,sub,cd,t,h,selfr=struct.unpack('<6I',pe.get_data(col,24))
                if sig!=1 or selfr!=col or t!=typ:continue
                for ss in noncode:
                    for loc in hits(ss.get_data(),struct.pack('<Q',base+col)):
                        vt=ss.VirtualAddress+loc+8
                        if vt%8:continue
                        entries=[]
                        for n in range(64):
                            fn=struct.unpack('<Q',pe.get_data(vt+n*8,8))[0]-base
                            if not any(s.Characteristics&0x20000000 and s.VirtualAddress<=fn<s.VirtualAddress+s.Misc_VirtualSize for s in pe.sections):break
                            entries.append(hex(fn))
                        if entries:tables.append({'name':name,'vtable':hex(vt),'subobject':sub,'methods':entries})
targets={int(t['vtable'],16):t for t in tables};constructors=[]
for sec in ([] if args.tables_only else pe.sections):
    if not sec.Characteristics&0x20000000:continue
    raw=sec.get_data()
    for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d][\s\S]{4}',raw):
        rva=sec.VirtualAddress+m.start();target=rva+7+struct.unpack_from('<i',m.group(),3)[0]
        if target not in targets:continue
        idx=bisect.bisect_right(starts,rva)-1
        if idx<0:continue
        begin,end=funcs[idx]
        if not begin<=rva<end:continue
        ins=list(md.disasm(pe.get_data(begin,min(end-begin,32768)),begin))
        if not any(i.address==rva for i in ins):continue
        constructors.append({'name':targets[target]['name'],'xref':hex(rva),'begin':hex(begin),'end':hex(end),
                             'disassembly':[f'{i.address:x} {i.mnemonic} {i.op_str}' for i in ins]})
(OUT/(args.output+'.json')).write_text(json.dumps({'tables':tables,'constructors':constructors},indent=2),encoding='utf8')
print(json.dumps({'tables':tables,'constructors':[{k:v for k,v in c.items() if k!='disassembly'} for c in constructors]}))
