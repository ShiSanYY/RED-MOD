"""Find 2976 targets through independently mapped 2944 direct call sites."""
from pathlib import Path
import json
import struct
import sys

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def main():
    targets = [int(arg, 16) for arg in sys.argv[1:]]
    if not targets:
        raise SystemExit('pass old 2944 target RVAs')
    prior_flow = json.loads((ROOT / 'research/update-2949/FLOW.json').read_text(encoding='utf-8'))
    new_map = json.loads((ROOT / 'research/update-2976/FLOW-CANDIDATES.json').read_text(encoding='utf-8'))['mappings']
    old_to_2949 = {}
    for flow in prior_flow.values():
        for old, new in flow['instruction_map'].items():
            if isinstance(new, str):
                old_to_2949.setdefault(old, set()).add(new)
    prior = pefile.PE(str(OLD), fast_load=True)
    current = pefile.PE(str(NEW), fast_load=True)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    rows = {hex(target): {'raw_callers': [], 'mapped': []} for target in targets}
    for section in prior.sections:
        if not section.Characteristics & 0x20000000:
            continue
        data = section.get_data()
        cursor = 0
        while True:
            at = data.find(b'\xe8', cursor)
            if at < 0 or at + 5 > len(data):
                break
            cursor = at + 1
            old_call = section.VirtualAddress + at
            target = old_call + 5 + struct.unpack_from('<i', data, at + 1)[0]
            if target not in targets:
                continue
            rows[hex(target)]['raw_callers'].append(hex(old_call))
            for mapped_2949 in old_to_2949.get(hex(old_call), ()):
                mapping = new_map.get(mapped_2949, {})
                for mapped_new in mapping.get('candidates', {}):
                    rva = int(mapped_new, 16)
                    ins = next(md.disasm(current.get_data(rva, 8), rva, count=1), None)
                    if ins is None:
                        continue
                    rows[hex(target)]['mapped'].append({'old_call': hex(old_call), 'mapped_2949': mapped_2949,
                                              'new_call': hex(rva), 'new_instruction': ins.mnemonic + ' ' + ins.op_str,
                                              'new_target': ins.op_str if ins.mnemonic == 'call' else None})
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
