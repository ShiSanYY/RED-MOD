"""Bounded instruction-validated field references; types remain unproven."""
import argparse,bisect,hashlib,json,re,struct
from pathlib import Path
import capstone,pefile
p=argparse.ArgumentParser();p.add_argument('--offset',type=lambda s:int(s,0),required=True);p.add_argument('--prefix',required=True);args=p.parse_args()
assert 0x80<=args.offset<0x400000 and re.fullmatch('[a-z0-9_]{1,48}',args.prefix)
ROOT=Path(__file__).resolve().parents[1];data=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(data).hexdigest()=='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
pe=pefile.PE(data=data,fast_load=True);pe.parse_data_directories(directories=[3]);base=pe.OPTIONAL_HEADER.ImageBase
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION);starts=[a for a,b in bounds]
engine=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);engine.detail=True
visited=set();out=[]
for section in pe.sections:
    if not section.Characteristics&0x20000000:continue
    for match in re.finditer(re.escape(struct.pack('<I',args.offset)),section.get_data()):
        at=section.VirtualAddress+match.start();i=bisect.bisect_right(starts,at)-1
        if i<0:continue
        begin,end=bounds[i]
        if at>=end or end-begin>65536 or begin in visited:continue
        visited.add(begin)
        for ins in engine.disasm(pe.get_data(begin,end-begin),base+begin):
            if any(op.type==capstone.CS_OP_MEM and op.mem.disp==args.offset and op.mem.base not in (capstone.x86_const.X86_REG_RIP,capstone.x86_const.X86_REG_RSP,capstone.x86_const.X86_REG_RBP) for op in ins.operands):
                out.append({'rva':hex(ins.address-base),'function':hex(begin),'instruction':ins.mnemonic+' '+ins.op_str})
path=ROOT/'research'/(args.prefix+'.json');path.write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps(out,indent=2))
