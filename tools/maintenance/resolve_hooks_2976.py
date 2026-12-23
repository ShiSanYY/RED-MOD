"""Find 2976 hook candidates from saved 2944 code and 2949 entry bytes."""

from pathlib import Path
import json
import re

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64, CS_GRP_CALL, CS_GRP_JUMP
from capstone.x86 import X86_OP_MEM, X86_REG_RIP


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research/update-2976'
OLD = ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def masked(md, data, rva):
    buf = bytearray()
    masks = set()
    for ins in md.disasm(data, rva):
        pos = len(buf)
        buf.extend(ins.bytes)
        if any(op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP for op in ins.operands):
            masks.update(range(pos + ins.disp_offset, pos + ins.disp_offset + ins.disp_size))
        if ins.group(CS_GRP_CALL) or ins.group(CS_GRP_JUMP):
            masks.update(range(pos + ins.imm_offset, pos + ins.imm_offset + ins.imm_size))
        if len(buf) >= 96:
            break
    return b''.join(b'.' if i in masks else re.escape(bytes([b])) for i, b in enumerate(buf))


def main():
    prior = pefile.PE(str(OLD), fast_load=True)
    current = pefile.PE(str(NEW), fast_load=True)
    sections = [(s.VirtualAddress, s.get_data()) for s in current.sections
                if s.Characteristics & 0x20000000]
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    hooks = json.loads((ROOT / 'research/update-2949/HOOK-RANGES.json').read_text('utf-8'))['hooks']
    result = []
    for hook in hooks:
        if hook['mod'] == '劲法颜色调整':
            continue
        old_rva = int(hook['rva'], 16)
        old_bytes = bytes.fromhex(hook['native_bytes'])
        exact = []
        for base, data in sections:
            cursor = 0
            while len(exact) < 10:
                at = data.find(old_bytes, cursor)
                if at < 0:
                    break
                exact.append(base + at)
                cursor = at + 1
        nearby = [x for x in exact if abs(x - old_rva) <= 0x1000]
        pattern_hits = []
        if 'prior_rva' in hook:
            source_rva = int(hook['prior_rva'], 16)
            pattern = masked(md, prior.get_data(source_rva, 160), source_rva)
            if len(pattern) >= 64:
                for base, data in sections:
                    for match in re.finditer(pattern, data, re.S):
                        pattern_hits.append(base + match.start())
                        if len(pattern_hits) >= 10:
                            break
        combined = sorted(set(nearby) & set(pattern_hits))
        if not combined:
            combined = sorted(set(nearby or pattern_hits))
        result.append({'mod': hook['mod'], 'rva_2949': hook['rva'],
                       'rva_2944': hook.get('prior_rva'),
                       'exact_2949_hits': list(map(hex, exact)),
                       'exact_hits_near_old': list(map(hex, nearby)),
                       'masked_2944_hits': list(map(hex, pattern_hits)),
                       'candidate_rvas_2976': list(map(hex, combined)),
                       'needs_native_review': True})
        if len(result) % 10 == 0:
            print('hooks', len(result), flush=True)
    out = {'hooks': result, 'unique_candidates': sum(len(r['candidate_rvas_2976']) == 1 for r in result),
           'scope': 'candidate addresses only; protected range, native structure, callback and game testing pending'}
    (OUT / 'HOOK-CANDIDATES.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('total', len(result), 'unique', out['unique_candidates'])


if __name__ == '__main__':
    main()
