"""Find instruction-verified RIP-relative references to a bounded RVA range."""
import argparse, bisect, hashlib, json, re, struct
import capstone, pefile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--rva',type=lambda s:int(s,0),required=True);p.add_argument('--size',type=int,default=32);p.add_argument('--prefix',required=True);a=p.parse_args()
if not 1<=a.size<=512 or not re.fullmatch('[a-z0-9_]{1,48}',a.prefix):raise ValueError('Invalid bounds')
root=Path(__file__).resolve().parents[1];data=(root/'research/binary_copy/CrimsonDesert.exe').read_bytes()
if hashlib.sha256(data).hexdigest()!='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454':raise ValueError('Wrong copy')
pe=pefile.PE(data=data,fast_load=True);pe.parse_data_directories(directories=[3]);base=pe.OPTIONAL_HEADER.ImageBase
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION);starts=[x[0] for x in bounds]
engine=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);engine.detail=True
visited=set();found=[]
for section in pe.sections:
    if not section.Characteristics&0x20000000:continue
    for match in re.finditer(rb'(?=[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....))',section.get_data(),re.S):
        at=section.VirtualAddress+match.start();target=at+5+struct.unpack('<i',match.group(1))[0]
        if not a.rva-4<=target<a.rva+a.size:continue
        i=bisect.bisect_right(starts,at)-1
        if i<0:continue
        begin,end=bounds[i]
        if at>=end or end-begin>65536 or begin in visited:continue
        visited.add(begin)
        for ins in engine.disasm(pe.get_data(begin,end-begin),base+begin):
            for op in ins.operands:
                if op.type==capstone.CS_OP_MEM and op.mem.base==capstone.x86_const.X86_REG_RIP:
                    rva=ins.address+ins.size+op.mem.disp-base
                    if a.rva<=rva<a.rva+a.size:
                        found.append({'at':hex(ins.address-base),'function':hex(begin),'target':hex(rva),'instruction':ins.mnemonic+' '+ins.op_str})
path=root/'research'/(a.prefix+'.json');path.write_text(json.dumps(found,indent=2),encoding='utf-8');print(json.dumps(found,indent=2))
