"""Bounded direct-branch CFG candidates from known entry RVAs, local EXE only.

Calls are recorded, not followed. Indirect branches stop a path explicitly.
Nearby tail calls may be included; this is not a recovered calling contract.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--rva',required=True,action='append',type=lambda v:int(v,0))
parser.add_argument('--prefix',required=True)
args=parser.parse_args()
if len(args.rva)>8 or not re.fullmatch('[a-z0-9_]{1,48}',args.prefix):raise ValueError('Invalid limits or prefix')
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
expected='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Hash changed')
pe=pefile.PE(data=data,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
engine=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);engine.detail=True
def executable(rva):
    return any(s.Characteristics&0x20000000 and s.VirtualAddress<=rva<s.VirtualAddress+s.Misc_VirtualSize for s in pe.sections)
def string(rva):
    if not 0<=rva<pe.OPTIONAL_HEADER.SizeOfImage:return None
    chunk=pe.get_data(rva,160)
    if b'\0' not in chunk:return None
    raw=chunk.split(b'\0')[0]
    return raw.decode('ascii') if len(raw)>=4 and all(32<=v<127 for v in raw) else None
reports=[];listing=[]
for entry in args.rva:
    if not executable(entry):raise ValueError('Entry not executable')
    queue=[entry];seen={};edges=[];calls=[];strings=[];stops=[]
    while queue and len(seen)<2500:
        pc=queue.pop(0)
        if pc in seen:continue
        while pc not in seen and len(seen)<2500:
            if not executable(pc) or abs(pc-entry)>0x100000:
                stops.append({'at':hex(pc),'reason':'outside bounded region'});break
            ins=next(engine.disasm(pe.get_data(pc,15),base+pc,count=1),None)
            if ins is None:
                stops.append({'at':hex(pc),'reason':'decode failed'});break
            seen[pc]=f'{pc:08x} {ins.mnemonic} {ins.op_str}'
            next_pc=pc+ins.size
            for op in ins.operands:
                if op.type==capstone.CS_OP_MEM and op.mem.base==capstone.x86_const.X86_REG_RIP:
                    target=next_pc+op.mem.disp
                    value=string(target)
                    if value:strings.append({'at':hex(pc),'rva':hex(target),'text':value})
            if ins.group(capstone.CS_GRP_CALL):
                calls.append({'at':hex(pc),'target':hex(ins.operands[0].imm-base) if ins.operands[0].type==capstone.CS_OP_IMM else ins.op_str})
            if ins.group(capstone.CS_GRP_RET):break
            if ins.group(capstone.CS_GRP_JUMP):
                if ins.operands[0].type==capstone.CS_OP_IMM:
                    dest=ins.operands[0].imm-base
                    edges.append({'from':hex(pc),'to':hex(dest)})
                    if abs(dest-entry)<=0x100000 and executable(dest):queue.append(dest)
                    else:stops.append({'at':hex(pc),'reason':'external branch','target':hex(dest)})
                else:stops.append({'at':hex(pc),'reason':'unresolved indirect branch','operand':ins.op_str})
                if ins.mnemonic=='jmp':break
            pc=next_pc
    limited=bool(queue) or len(seen)>=2500
    reports.append({'entry':hex(entry),'instructions':len(seen),'limit_reached':limited,
                    'calls':calls,'strings':strings,'edges':edges,'stops':stops})
    listing.append('\nENTRY '+hex(entry));listing.extend(seen[k] for k in sorted(seen))
report={'sha256':expected,'scope':__doc__,'entries':reports}
(ROOT/f'research/speed-effects-2850/{args.prefix}.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
(ROOT/f'research/speed-effects-2850/{args.prefix}.txt').write_text('\n'.join(listing),encoding='utf-8')
print(json.dumps(reports,indent=2))
