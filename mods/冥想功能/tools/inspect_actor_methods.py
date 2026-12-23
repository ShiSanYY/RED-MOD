"""Map observed component vtables against the hashed local EXE copy only.

No process access, invocation or patching. Function names remain unknown.
"""
import bisect
import hashlib
import json
import struct
from pathlib import Path

import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]


def main():
    data=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
    expected=json.loads((ROOT/'research/executable_inspection.json').read_text(encoding='utf-8'))['sha256']
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError('Local EXE hash changed')
    observed=json.loads((ROOT/'research/latest_runtime_observation.json').read_text(encoding='utf-8'))
    survey=observed.get('actor_survey',{})
    if survey.get('identity')!='Kliff' or not survey.get('stable'):
        raise ValueError('Requires stable Kliff observation')
    pe=pefile.PE(data=data,fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
    base=pe.OPTIONAL_HEADER.ImageBase
    funcs=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts=[f[0] for f in funcs]
    engine=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    engine.detail=True
    def executable(rva):
        return any(s.VirtualAddress<=rva<s.VirtualAddress+s.Misc_VirtualSize and s.Characteristics&0x20000000 for s in pe.sections)
    def string_at(rva):
        if not 0<=rva<pe.OPTIONAL_HEADER.SizeOfImage:return None
        raw=pe.get_data(rva,160).split(b'\0',1)[0]
        if len(raw)<6 or any(c<32 or c>126 for c in raw):return None
        return raw.decode('ascii')
    result={'sha256':expected,'source_observation_utc':observed.get('observed_at_utc'),
            'status':'Static method candidates only; not callable interfaces','components':[],'functions':{}}
    queue=[]
    for comp in survey['components']:
        if not any(t in comp['rtti']['type'] for t in ['CharacterControl','InputActor','GamePlayState','SkillActor','FrameEvent']):continue
        vt=int(comp['rtti']['vtable_rva'],16)
        item={'type':comp['rtti']['type'],'vtable_rva':hex(vt),'methods':[]}
        for slot in range(256):
            chunk=pe.get_data(vt+slot*8,8)
            if len(chunk)!=8:break
            ptr=struct.unpack('<Q',chunk)[0]
            rva=ptr-base
            if not executable(rva):break
            item['methods'].append({'slot':slot,'rva':hex(rva)})
            queue.append((rva,0))
        item['scan_limit_reached']=len(item['methods'])==256
        result['components'].append(item)
    listing=[]
    seen=set()
    while queue and len(seen)<600:
        rva,depth=queue.pop(0)
        if rva in seen:continue
        seen.add(rva)
        idx=bisect.bisect_right(starts,rva)-1
        bound=funcs[idx] if idx>=0 and funcs[idx][0]<=rva<funcs[idx][1] else None
        end=min(bound[1],rva+8192) if bound else rva+64
        info={'rva':hex(rva),'depth':depth,'unwind_range':[hex(v) for v in bound] if bound else None,
              'direct_calls':[],'tail_jumps':[],'strings':[],'indirect_calls':[],'truncated':bool(bound and bound[1]>end)}
        listing.append('\nFUNCTION '+hex(rva)+' depth='+str(depth))
        for ins in engine.disasm(pe.get_data(rva,end-rva),base+rva):
            listing.append(f'{ins.address-base:08x} {ins.mnemonic} {ins.op_str}')
            if ins.mnemonic=='call':
                if ins.operands and ins.operands[0].type==capstone.CS_OP_IMM:
                    dest=ins.operands[0].imm-base
                    info['direct_calls'].append(hex(dest))
                    if depth<1 and executable(dest):queue.append((dest,depth+1))
                else:info['indirect_calls'].append({'rva':hex(ins.address-base),'operand':ins.op_str})
            if ins.mnemonic=='jmp' and ins.operands[0].type==capstone.CS_OP_IMM:
                dest=ins.operands[0].imm-base
                if executable(dest) and (not bound or not bound[0]<=dest<bound[1]):
                    info['tail_jumps'].append(hex(dest))
                    if depth<1:queue.append((dest,depth+1))
            for operand in ins.operands:
                if operand.type==capstone.CS_OP_MEM and operand.mem.base==capstone.x86_const.X86_REG_RIP:
                    address=ins.address+ins.size+operand.mem.disp-base
                    text=string_at(address)
                    if text:info['strings'].append({'rva':hex(address),'text':text})
            if not bound and ins.mnemonic in ('ret','jmp'):break
        result['functions'][hex(rva)]=info
    result['function_limit_reached']=bool(queue)
    (ROOT/'research/actor_method_map.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'research/actor_method_disassembly.txt').write_text('\n'.join(listing),encoding='utf-8')
    print(json.dumps({'components':[{ 'type':c['type'],'methods':len(c['methods'])} for c in result['components']],
                      'functions':len(seen),'limit_reached':bool(queue),
                      'string_references':[{'function':k,**s} for k,v in result['functions'].items() for s in v['strings']]},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
