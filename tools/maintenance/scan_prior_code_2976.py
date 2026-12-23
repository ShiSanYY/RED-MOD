"""Scan each reviewed 2944 code RVA for a masked 2976 counterpart."""

from collections import Counter
from pathlib import Path
import json
import re

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

from resolve_hooks_2976 import masked


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research/update-2976'
OLD = ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def main():
    old = pefile.PE(str(OLD), fast_load=True)
    new = pefile.PE(str(NEW), fast_load=True)
    code = [(s.VirtualAddress, s.get_data()) for s in new.sections if s.Characteristics & 0x20000000]
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    saved = json.loads((ROOT / 'research/update-2949/relocation-evidence.json').read_text('utf-8'))
    result = {}
    for key, item in sorted(saved.items(), key=lambda pair: int(pair[0], 16)):
        rva = int(key, 16)
        section = old.get_section_by_rva(rva)
        if section is None or not section.Characteristics & 0x20000000:
            continue
        pattern = masked(md, old.get_data(rva, 160), rva)
        hits = []
        if len(pattern) >= 64:
            for base, data in code:
                for match in re.finditer(pattern, data, re.S):
                    hits.append(hex(base + match.start()))
                    if len(hits) >= 5:
                        break
        result[item['new']] = {'prior_2944': key, 'hits': hits,
                               'pattern_bytes': len(pattern), 'unique': len(hits) == 1}
        if len(result) % 25 == 0:
            print('code sites', len(result), flush=True)
    out = {'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
           'counts': dict(Counter(len(row['hits']) for row in result.values())),
           'sites': result, 'scope': 'code pattern leads only; native semantics and exact protection pending'}
    (OUT / 'PRIOR-CODE-SCAN.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(out['counts']))


if __name__ == '__main__':
    main()
