"""Compare candidate hook bodies with independently saved 2944 native code."""

from collections import defaultdict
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
    hooks = json.loads((ROOT / 'research/update-2976/HOOK-CANDIDATES.json').read_text('utf-8'))['hooks']
    historical = json.loads((ROOT / 'research/update-2949/FLOW.json').read_text('utf-8'))
    rows = []
    for hook in hooks:
        candidates = hook['candidate_rvas_2976']
        prior = hook['rva_2944']
        if not prior or len(candidates) != 1:
            rows.append({'mod': hook['mod'], 'rva_2949': hook['rva_2949'],
                         'status': 'unresolved candidate'})
            continue
        flow = compare(old, new, int(prior, 16), int(candidates[0], 16))
        old_flow = historical.get(prior)
        stable = (not flow['differences'] and not flow['limited'] and old_flow is not None
                  and not old_flow['differences'] and not old_flow['limited'])
        rows.append({'mod': hook['mod'], 'rva_2949': hook['rva_2949'],
                     'rva_2976': candidates[0], 'status': 'stable native flow' if stable else 'review',
                     'old_2949_flow_present': old_flow is not None,
                     'old_2949_differences': old_flow['differences'] if old_flow else None,
                     'flow_2976': flow})
    summary = defaultdict(lambda: {'stable': 0, 'review': 0, 'unresolved': 0})
    for row in rows:
        key = 'stable' if row['status'] == 'stable native flow' else ('unresolved' if row['status'] == 'unresolved candidate' else 'review')
        summary[row['mod']][key] += 1
    out = ROOT / 'research/update-2976/HOOK-FLOW.json'
    out.write_text(json.dumps({'summary': summary, 'hooks': rows,
                               'scope': 'native flow signatures, not full runtime semantics or game effects'},
                              ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
