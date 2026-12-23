"""Compose reviewed native-flow call, data and instruction mappings to 2976."""

from collections import defaultdict
from pathlib import Path
import json
import re

import pefile


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research/update-2976'
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def main():
    prior = json.loads((ROOT / 'research/update-2949/FLOW.json').read_text('utf-8'))
    hooks = json.loads((OUT / 'HOOK-FLOW.json').read_text('utf-8'))['hooks']
    proposals = defaultdict(lambda: defaultdict(set))
    for hook in hooks:
        if hook['status'] != 'stable native flow':
            continue
        new = hook['flow_2976']
        old = prior[new['old']]
        for field in ('instruction_map', 'calls', 'rip'):
            for original in set(old[field]) & set(new[field]):
                left = old[field][original]
                right = new[field][original]
                left = [left] if isinstance(left, str) else left
                right = [right] if isinstance(right, str) else right
                if len(left) == len(right) == 1:
                    proposals[left[0]][right[0]].add(hook['rva_2949'] + ':' + field)
    anchors = json.loads((OUT / 'EXACT-ANCHORS.json').read_text('utf-8'))['anchors']
    for item in anchors:
        if item['unique']:
            proposals[item['rva_2949']][item['candidate_rvas_2976'][0]].add('exact native bytes')
    for hook in hooks:
        if hook.get('rva_2976') and hook['status'] == 'stable native flow':
            proposals[hook['rva_2949']][hook['rva_2976']].add('matched hook flow')
    code_scan = json.loads((OUT / 'PRIOR-CODE-SCAN.json').read_text('utf-8'))['sites']
    for old_2949, item in code_scan.items():
        if item['unique']:
            proposals[old_2949][item['hits'][0]].add('masked 2944 native code')
    data_scan = json.loads((OUT / 'PRIOR-DATA-SCAN.json').read_text('utf-8'))['sites']
    for old_2949, item in data_scan.items():
        if item['unique']:
            proposals[old_2949][item['candidate_rvas_2976'][0]].add(item['kind'] + ' native evidence')
    reviewed = json.loads((OUT / 'REVIEWED-SUPPLEMENTS.json').read_text('utf-8'))['mappings']
    for old_2949, item in reviewed.items():
        proposals[old_2949][item['new']].add(item['evidence'])
    result = {old: {'candidates': {new: sorted(evidence) for new, evidence in leads.items()},
                    'unique': len(leads) == 1} for old, leads in proposals.items()}
    pe = pefile.PE(str(GAME), fast_load=True)
    source = {}
    for mod in sorted((ROOT / 'mods').iterdir()):
        base = mod / 'src/game-2949'
        if not base.is_dir():
            continue
        literals = set()
        for path in base.rglob('*'):
            if not path.is_file() or path.suffix.lower() not in ('.cpp', '.hpp', '.h', '.inl', '.s'):
                continue
            for raw in re.findall(r'\b0x([0-9a-fA-F]{5,8})\b', path.read_text('utf-8-sig')):
                value = int(raw, 16)
                if 0x10000 <= value < pe.OPTIONAL_HEADER.SizeOfImage:
                    literals.add(hex(value))
        source[mod.name] = {'total_rva_like_literals': len(literals),
                            'unique_mapped': sorted(x for x in literals if result.get(x, {}).get('unique')),
                            'unmapped': sorted(x for x in literals if x not in result),
                            'conflicting': sorted(x for x in literals if x in result and not result[x]['unique'])}
    output = {'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
              'proposal_count': len(result), 'unique_count': sum(v['unique'] for v in result.values()),
              'mappings': result, 'source_coverage': source,
              'scope': 'stable hook flow and exact bytes only; numeric constants require source review'}
    (OUT / 'FLOW-CANDIDATES.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: {'total': v['total_rva_like_literals'], 'mapped': len(v['unique_mapped']),
                          'unmapped': len(v['unmapped']), 'conflicting': len(v['conflicting'])}
                      for k, v in source.items()}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
