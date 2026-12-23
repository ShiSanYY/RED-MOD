"""Cross-check published player/damage/world signatures on the EXE copy only."""
from pathlib import Path
import hashlib
import json
import re
import struct
import pefile
import capstone

ROOT = Path(__file__).resolve().parents[1]


def main():
    exe = ROOT/'research/binary_copy/CrimsonDesert.exe'
    pe = pefile.PE(str(exe),fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
    sections = [(s.VirtualAddress,s.get_data()) for s in pe.sections if s.Characteristics & 0x20000000]
    source = ROOT/'research/third_party/player-status-modifier/fix309/src/scanner.cpp'
    text = source.read_text(encoding='utf-8-sig')
    patterns=[]
    for name,next_name in [('ScanForPlayerPointerCapture','ScanForMountPointerCapture'),('ScanForDamageBattleAccess','ScanForDragonVillageSummonJump')]:
        block = text[text.index(name+'()'):text.index(next_name+'()')]
        for match in re.finditer(r'\{\s*"([^"]+)"\s*,\s*"([0-9A-F? ]+)"\s*,\s*(\d+)\s*,',block):
            patterns.append({'role':name,'name':match[1],'pattern':match[2], 'offset':int(match[3]), 'source':str(source.relative_to(ROOT))})
    anchor = ROOT/'research/third_party/CrimsonDesertTools/CrimsonDesertCore/include/cdcore/anchors.hpp'
    text = anchor.read_text(encoding='utf-8-sig')
    block = text[text.index('k_worldSystemCandidates[]'):].split('};',1)[0]
    for match in re.finditer(r'\{\s*"([^"]+)"\s*,\s*((?:"[0-9A-F? ]+"\s*)+),\s*ResolveMode::RipRelative,\s*(\d+),\s*(\d+)',block):
        pattern = ''.join(re.findall(r'"([^"]+)"',match[2]))
        patterns.append({'role':'WorldSystem','name':match[1],'pattern':pattern,'displacement':int(match[3]),'instruction_end':int(match[4]),'source':str(anchor.relative_to(ROOT))})
    disassembler=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    report={'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'status':'Static evidence only; no runtime access or injection.', 'patterns':[]}
    for row in patterns:
        regex=re.compile(b''.join(b'.' if '?' in token else re.escape(bytes.fromhex(token)) for token in row['pattern'].split()),re.DOTALL)
        hits=[]
        for base,data in sections:
            for match in regex.finditer(data):
                rva=base+match.start()
                hit={'match_rva':hex(rva)}
                if 'displacement' in row:
                    delta=struct.unpack('<i',pe.get_data(rva+row['displacement'],4))[0]
                    hit['global_pointer_rva']=hex(rva+row['instruction_end']+delta)
                else:
                    hit['candidate_hook_rva']=hex(rva+row['offset'])
                funcs=[e.struct for e in pe.DIRECTORY_ENTRY_EXCEPTION if e.struct.BeginAddress<=rva<e.struct.EndAddress]
                if len(funcs)==1:
                    hit['function_range']=[hex(funcs[0].BeginAddress),hex(funcs[0].EndAddress)]
                hit['context']=[f'{i.address:x} {i.mnemonic} {i.op_str}' for i in disassembler.disasm(pe.get_data(rva,96),pe.OPTIONAL_HEADER.ImageBase+rva)]
                hits.append(hit)
        row['hits']=hits;report['patterns'].append(row)
        print(f'{row["role"]}/{row["name"]}: {len(hits)} matches')
    (ROOT/'research/runtime_candidate_scan.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':main()
