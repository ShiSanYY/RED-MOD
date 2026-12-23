"""Compare saved 2944 firearm native bodies with current 2976 bodies."""

from pathlib import Path
import json
import sys

import pefile


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/maintenance'))
from compare_flow import compare


def main():
    old = pefile.PE(str(ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'), fast_load=True)
    new = pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe', fast_load=True)
    sites = [(0x2e67280, 0x2e67300), (0x2e6d130, 0x2e6d1b0), (0x2e6da20, 0x2e6daa0)]
    rows = [compare(old, new, a, b) for a, b in sites]
    assert all(not r['differences'] and not r['limited'] for r in rows)
    prior = json.loads((ROOT / 'research/update-2949/FLOW.json').read_text('utf-8'))
    for a, _ in sites:
        historical = prior[hex(a)]
        assert not historical['differences'] and not historical['limited']
    out = ROOT / 'mods/火枪免装弹/research/update-2976/NATIVE-FLOW.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
                               'flows': rows, '2944_to_2949_equivalent': True,
                               'scope': 'native bodies and fields in these functions; live state and callback effects separate'},
                              ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print([(r['old'], r['new'], r['instructions'], len(r['differences'])) for r in rows])


if __name__ == '__main__':
    main()
