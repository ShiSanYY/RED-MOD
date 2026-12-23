"""Compose saved 2944→2949 reviewed RVAs with 2944→2976 pattern leads."""

from collections import Counter, defaultdict
from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research/update-2976'


def main():
    prior = json.loads((ROOT / 'research/update-2949/relocation-evidence.json').read_text('utf-8'))
    current = json.loads((OUT / 'relocation/code-map.json').read_text('utf-8'))
    anchors = json.loads((OUT / 'EXACT-ANCHORS.json').read_text('utf-8'))['anchors']
    unique_anchors = defaultdict(set)
    for row in anchors:
        if row['unique']:
            unique_anchors[row['rva_2949']].add(row['candidate_rvas_2976'][0])
    result = {}
    for old, info in prior.items():
        rva_2949 = info['new']
        leads = set(current.get(old, {}).get('candidates', []))
        if len(leads) > 1:
            leads.clear()
        leads.update(unique_anchors.get(rva_2949, set()))
        result[rva_2949] = {'prior_2944': old, 'prior_evidence': info['evidence'],
                            'candidate_rvas_2976': sorted(leads),
                            'source': 'native pattern and/or saved exact guard; semantics pending'}
    for old, leads in unique_anchors.items():
        if old not in result:
            result[old] = {'prior_2944': None, 'candidate_rvas_2976': sorted(leads),
                           'source': 'saved exact guard only; semantics pending'}
    counts = Counter(len(row['candidate_rvas_2976']) for row in result.values())
    out = {'mapped_2949_rvas': len(result), 'candidate_count_histogram': dict(counts),
           'candidates': result}
    (OUT / 'CANDIDATE-MAP.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'mapped_2949_rvas': len(result), 'candidate_count_histogram': dict(counts)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
