"""Static inspection of a regular EXE copy, without launching the game."""
import hashlib
import json
import re
from pathlib import Path
import pefile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
PATTERNS = {
    # Research reference: tkhquang/CrimsonDesertTools (MIT), combat-state-research.md.
    'hud_battle_prologue': '48 89 5C 24 ?? 48 89 74 24 ?? 48 89 7C 24 ?? 55 48 8B EC 48 81 EC ?? ?? ?? ?? 48 8B ??',
    'hud_battle_body': 'C7 45 ?? 03 00 00 00 48 8D 45 ?? 48 89 45 ?? 89 4D ?? C7 45 ?? 03 00 00 00 84 D2 0F 84',
}


def main():
    copy = ROOT / 'research/binary_copy/CrimsonDesert.exe'
    copy.parent.mkdir(parents=True, exist_ok=True)
    data = SOURCE.read_bytes()
    source_hash = hashlib.sha256(data).hexdigest()
    if not copy.exists() or hashlib.sha256(copy.read_bytes()).hexdigest() != source_hash:
        copy.write_bytes(data)
    data = copy.read_bytes()
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
    result = {'source':str(SOURCE), 'sha256':source_hash, 'size':len(data), 'image_base':hex(pe.OPTIONAL_HEADER.ImageBase), 'patterns':{}, 'sections':[]}
    for section in pe.sections:
        result['sections'].append({'name':section.Name.rstrip(b'\0').decode('ascii','replace'), 'rva':hex(section.VirtualAddress), 'raw_size':section.SizeOfRawData, 'executable':bool(section.Characteristics & 0x20000000)})
    for name, text in PATTERNS.items():
        regex = re.compile(b''.join(b'.' if x == '??' else re.escape(bytes.fromhex(x)) for x in text.split()), re.DOTALL)
        hits = []
        for section in pe.sections:
            if not section.Characteristics & 0x20000000:
                continue
            for match in regex.finditer(section.get_data()):
                hits.append({'rva':hex(section.VirtualAddress + match.start()), 'file_offset':hex(section.PointerToRawData + match.start()), 'bytes':match.group().hex(' ')})
        result['patterns'][name] = hits
    body_hits = result['patterns']['hud_battle_body']
    if len(body_hits) == 1:
        rva = int(body_hits[0]['rva'],16)
        functions = [e.struct for e in getattr(pe,'DIRECTORY_ENTRY_EXCEPTION',[])
                     if e.struct.BeginAddress <= rva < e.struct.EndAddress]
        if len(functions) == 1:
            func = functions[0]
            result['combat_candidate'] = {'function_begin_rva':hex(func.BeginAddress),
                'function_end_rva':hex(func.EndAddress), 'body_offset':hex(rva-func.BeginAddress),
                'unwind_verified_boundary':True, 'runtime_verified':False}
            import capstone
            engine = capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
            listing = '\n'.join(f'{i.address:016x} {i.mnemonic} {i.op_str}' for i in engine.disasm(
                pe.get_data(func.BeginAddress,func.EndAddress-func.BeginAddress),
                pe.OPTIONAL_HEADER.ImageBase+func.BeginAddress))
            (ROOT/'research/combat_candidate_disassembly.txt').write_text(listing,encoding='utf-8')
    terms = re.compile(rb'meditat|resurrect|revive|invincib|godmode|timescale|time_scale|battle.state|playanimation|actionchart|sequencer', re.I)
    strings = []
    for match in re.finditer(rb'[\x20-\x7e]{7,512}', data):
        if terms.search(match.group()):
            strings.append({'file_offset':hex(match.start()), 'text':match.group().decode('ascii')})
    result['candidate_strings'] = strings
    result['status'] = 'Static candidates only; no runtime semantics or hook validated.'
    (ROOT / 'research/executable_inspection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'sha256':source_hash, 'pattern_counts':{k:len(v) for k,v in result['patterns'].items()},'candidate_strings':len(strings)},indent=2))


if __name__ == '__main__':
    main()
