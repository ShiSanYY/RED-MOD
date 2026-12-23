"""Resolve meditation native guard RVAs through saved 2944 code and current jumps."""
from pathlib import Path
from collections import defaultdict
import json
import re
import struct
import sys

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

from resolve_hooks_2976 import masked

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'mods/冥想功能'
OLD = ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
OUT = MOD / 'research/update-2976/ENTITY-GUARD-LEADS.json'


def rows(path):
    text = path.read_text(encoding='utf-8')
    return [int(value, 16) for value in re.findall(r'^\{(0x[0-9a-f]+),\s*\{', text, re.M)]


def main():
    old_rows = rows(MOD / 'build/game-2944/entity_guards.hpp')
    prior_rows = rows(MOD / 'src/game-2949/entity_guards.hpp')
    assert len(old_rows) == len(prior_rows) == 27
    old = pefile.PE(str(OLD), fast_load=True)
    current = pefile.PE(str(NEW), fast_load=True)
    code = [(s.VirtualAddress, s.get_data()) for s in current.sections if s.Characteristics & 0x20000000]
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    mapping = json.loads((ROOT / 'research/update-2976/FLOW-CANDIDATES.json').read_text(encoding='utf-8'))['mappings']
    report = []
    target_to_rows = defaultdict(list)
    for prior, old_rva in zip(prior_rows, old_rows):
        known = list(mapping.get(hex(prior), {}).get('candidates', {}))
        row = {'rva_2944': hex(old_rva), 'rva_2949': hex(prior), 'direct_map': known,
               'old_trampoline': old.get_data(old_rva, 1) == b'\xe9'}
        if known:
            report.append(row)
            continue
        start = old_rva
        if row['old_trampoline']:
            start += 5 + struct.unpack('<i', old.get_data(old_rva + 1, 4))[0]
        row['old_body'] = hex(start)
        attempts = []
        for width in (64, 48, 32):
            pattern = masked(md, old.get_data(start, width), start)
            hits = []
            for base, data in code:
                hits.extend(base + match.start() for match in re.finditer(pattern, data, re.S))
                if len(hits) > 20:
                    break
            attempts.append({'width': width, 'hits': list(map(hex, hits[:20]))})
            if len(hits) == 1:
                row['current_body'] = hex(hits[0])
                target_to_rows[hits[0]].append(row)
                break
        row['body_search'] = attempts
        report.append(row)
    if target_to_rows:
        for base, data in code:
            cursor = 0
            while True:
                at = data.find(b'\xe9', cursor)
                if at < 0 or at + 5 > len(data):
                    break
                cursor = at + 1
                rva = base + at
                target = rva + 5 + struct.unpack_from('<i', data, at + 1)[0]
                for row in target_to_rows.get(target, ()):
                    row.setdefault('current_jump_callers', []).append(hex(rva))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({'game_build': '1.0.0.2976', 'rows': report}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'rows': len(report), 'known': sum(bool(r['direct_map']) for r in report),
                      'body_unique': sum('current_body' in r for r in report),
                      'unresolved': [r['rva_2949'] for r in report if not r['direct_map'] and 'current_body' not in r]}, indent=2))


if __name__ == '__main__':
    main()
