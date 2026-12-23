"""Find selected RIP-relative string references in the local EXE copy."""
import bisect
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path
import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',action='append')
    parser.add_argument('--prefix',default='animation_string_references')
    args=parser.parse_args()
    if not re.fullmatch('[a-z0-9_]{1,48}',args.prefix):raise ValueError('Invalid output prefix')
    source=json.loads((ROOT/'research/executable_inspection.json').read_text(encoding='utf-8'))
    data=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
    if hashlib.sha256(data).hexdigest()!=source['sha256']:raise ValueError('EXE hash mismatch')
    pe=pefile.PE(data=data,fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
    base=pe.OPTIONAL_HEADER.ImageBase
    wanted=('PlayAnimation','Meditation','IsInvincible','_meditationResourceList','_invincibility')
    targets={pe.get_rva_from_offset(int(s['file_offset'],16)):s['text'] for s in source['candidate_strings']
             if any(w==s['text'].strip() or s['text'].strip()=='_'+w for w in wanted)}
    # Prefix-containing printable regions include the actual string after a space.
    for s in source['candidate_strings']:
        if s['text'].startswith(' ') and s['text'].strip() in wanted:
            targets[pe.get_rva_from_offset(int(s['file_offset'],16)+1)]=s['text'].strip()
    if args.name:
        if len(args.name)>12:raise ValueError('Too many names')
        targets={}
        for name in args.name:
            encoded=name.encode('ascii')+b'\0'
            if not 1<len(encoded)<=120:raise ValueError('Name length')
            for match in re.finditer(re.escape(encoded),data):
                targets[pe.get_rva_from_offset(match.start())]=name
    functions=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts=[x[0] for x in functions]
    engine=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    engine.detail=True
    refs=[]
    # REX.W + LEA/MOV + mod=00, r/m=101. This is a bounded subset,
    # not a claim of exhaustive reference recovery.
    pattern=re.compile(rb'[\x48-\x4f][\x8d\x8b][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....',re.DOTALL)
    for sec in pe.sections:
        if not sec.Characteristics&0x20000000:continue
        raw=sec.get_data()
        for match in pattern.finditer(raw):
            rva=sec.VirtualAddress+match.start()
            target=rva+7+struct.unpack_from('<i',match.group(),3)[0]
            if target not in targets:continue
            idx=bisect.bisect_right(starts,rva)-1
            bounds=functions[idx] if idx>=0 and functions[idx][0]<=rva<functions[idx][1] else None
            # Decode from a real function boundary to reject coincidental bytes.
            verified=False
            context=[]
            if bounds and rva-bounds[0]<=131072:
                for ins in engine.disasm(pe.get_data(bounds[0],min(bounds[1]-bounds[0],rva-bounds[0]+80)),base+bounds[0]):
                    if ins.address-base==rva:verified=True
                    if rva-64<=ins.address-base<=rva+64:context.append(f'{ins.address-base:08x} {ins.mnemonic} {ins.op_str}')
            refs.append({'text':targets[target],'string_rva':hex(target),'instruction_rva':hex(rva),
                         'function':[hex(v) for v in bounds] if bounds else None,
                         'instruction_boundary_verified':verified,'context':context})
    report={'sha256':source['sha256'],'scope':'REX.W LEA/MOV RIP-relative subset; static only','references':refs}
    (ROOT/'research'/(args.prefix+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
