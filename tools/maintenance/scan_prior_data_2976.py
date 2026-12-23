"""Map source-used 2949 RTTI and globals through 2944 native evidence."""

from collections import Counter
from pathlib import Path
import json
import re
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_OP_MEM, X86_REG_RIP

from resolve_hooks_2976 import masked


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research/update-2976'
OLD = ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def main():
    old = pefile.PE(str(OLD), fast_load=True)
    new = pefile.PE(str(NEW), fast_load=True)
    raw = new.__data__
    base = old.OPTIONAL_HEADER.ImageBase
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    code = [(s.VirtualAddress, s.get_data()) for s in new.sections if s.Characteristics & 0x20000000]
    mapping = json.loads((ROOT / 'research/update-2949/relocation-evidence.json').read_text('utf-8'))
    prior_data = json.loads((ROOT / 'research/update-2949/data-map.json').read_text('utf-8'))
    source = json.loads((OUT / 'FLOW-CANDIDATES.json').read_text('utf-8'))['source_coverage']
    needed = {x for mod in source.values() for x in mod['unmapped']}
    target_old = {old_rva: info['new'] for old_rva, info in mapping.items()
                  if info['new'] in needed and old_rva in prior_data}
    rows = {}

    def rip_targets(at):
        ins = next(md.disasm(new.get_data(at, 15), at, count=1), None)
        return ([ins.address + ins.size + op.mem.disp for op in ins.operands
                 if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP] if ins else [])

    for old_rva, current_rva in sorted(target_old.items(), key=lambda pair: int(pair[0], 16)):
        info = prior_data[old_rva]
        candidates = set()
        evidence = []
        if info['kind'] == 'RTTI':
            rva = int(old_rva, 16)
            col = struct.unpack('<Q', old.get_data(rva - 8, 8))[0] - base
            signature, offset, cd, type_rva, _, self_rva = struct.unpack('<6I', old.get_data(col, 24))
            assert signature == 1 and self_rva == col
            name = old.get_data(type_rva + 16, 300).split(b'\0')[0]
            assert name.decode() == info['name']
            for found in re.finditer(re.escape(name + b'\0'), raw):
                try:
                    new_type = new.get_rva_from_offset(found.start()) - 16
                except pefile.PEFormatError:
                    continue
                for ref in re.finditer(re.escape(struct.pack('<I', new_type)), raw):
                    pos = ref.start() - 12
                    if pos < 0:
                        continue
                    try:
                        fields = struct.unpack_from('<6I', raw, pos)
                        new_col = new.get_rva_from_offset(pos)
                    except (struct.error, pefile.PEFormatError):
                        continue
                    if fields[:3] != (1, offset, cd) or fields[5] != new_col:
                        continue
                    for pointer in re.finditer(re.escape(struct.pack('<Q', base + new_col)), raw):
                        try:
                            candidates.add(new.get_rva_from_offset(pointer.start()) + 8)
                        except pefile.PEFormatError:
                            continue
            evidence.append('RTTI name and complete locator fields')
        else:
            for ref in info.get('references', [])[:4]:
                old_instruction = int(ref['old_instruction'], 16)
                old_ins = next(md.disasm(old.get_data(old_instruction, 15), old_instruction, count=1), None)
                if not old_ins or int(old_rva, 16) not in [old_ins.address + old_ins.size + op.mem.disp
                          for op in old_ins.operands if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP]:
                    continue
                pattern = masked(md, old.get_data(old_instruction, 160), old_instruction)
                hits = []
                if len(pattern) >= 64:
                    for start, data in code:
                        for match in re.finditer(pattern, data, re.S):
                            hits.append(start + match.start())
                            if len(hits) >= 5:
                                break
                if len(hits) == 1:
                    targets = rip_targets(hits[0])
                    if len(targets) == 1:
                        candidates.add(targets[0])
                        evidence.append('RIP reference ' + ref['old_instruction'] + '→' + hex(hits[0]))
        rows[current_rva] = {'old_2944': old_rva, 'kind': info['kind'],
                             'candidate_rvas_2976': list(map(hex, sorted(candidates))),
                             'evidence': evidence, 'unique': len(candidates) == 1}
        if len(rows) % 15 == 0:
            print('data sites', len(rows), flush=True)
    out = {'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
           'counts': dict(Counter(len(v['candidate_rvas_2976']) for v in rows.values())),
           'sites': rows, 'scope': 'independent RTTI and native RIP leads; live object verification separate'}
    (OUT / 'PRIOR-DATA-SCAN.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(out['counts']))


if __name__ == '__main__':
    main()
