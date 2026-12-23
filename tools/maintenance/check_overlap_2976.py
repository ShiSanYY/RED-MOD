"""Audit currently resolved 2976 hook ranges across active Mods."""

from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research/update-2976'


def main():
    saved = json.loads((ROOT / 'research/update-2949/HOOK-RANGES.json').read_text('utf-8'))['hooks']
    new = json.loads((OUT / 'HOOK-CANDIDATES.json').read_text('utf-8'))['hooks']
    assert len(new) == len(saved) - 2
    rows = []
    reviewed = {'0x107dade0': '0x109a8ba0', '0xc7443ab': '0xc7efdeb',
                '0x28f2c00': '0x28f2c70'}
    for old, item in zip((x for x in saved if x['mod'] != '劲法颜色调整'), new):
        assert old['mod'] == item['mod'] and old['rva'] == item['rva_2949']
        candidates = item['candidate_rvas_2976'] or ([reviewed[old['rva']]] if old['rva'] in reviewed else [])
        if len(candidates) != 1:
            continue
        rows.append({'mod': old['mod'], 'rva': candidates[0],
                     'covered_bytes': old.get('covered_bytes', old['audit_bytes']),
                     'audit_bytes': old['audit_bytes'], 'type': old['type']})
    overlaps = []
    for i, a in enumerate(rows):
        a0 = int(a['rva'], 16)
        for b in rows[:i]:
            b0 = int(b['rva'], 16)
            if a['mod'] != b['mod'] and a0 < b0 + b['audit_bytes'] and b0 < a0 + a['audit_bytes']:
                overlaps.append([a, b])
    assert not overlaps
    report = {'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
              'resolved_hooks': rows, 'unresolved_count': len(new) - len(rows),
              'overlaps': overlaps,
              'scope': 'resolved native candidates only; actual installed third-party hooks and callbacks separate'}
    (OUT / 'HOOK-OVERLAP.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print({'resolved': len(rows), 'unresolved': report['unresolved_count'], 'overlaps': len(overlaps)})


if __name__ == '__main__':
    main()
