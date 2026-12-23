"""Freeze current deliveries and compare saved 2949 guards with the 2976 EXE.

This is a read-only inventory of the game and existing packages. Matches are
research leads, not compatibility or release approval.
"""

from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import zipfile

import pefile


ROOT = Path(__file__).resolve().parents[2]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
OUT = ROOT / 'research/update-2976'
EXPECTED = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
RETIRED = {'劲法颜色调整', '冰冻特效移除'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    assert sha(GAME.read_bytes()) == EXPECTED
    pe = pefile.PE(str(GAME), fast_load=True)
    packages = []
    sources = {}
    for mod in sorted((ROOT / 'mods').iterdir()):
        if not mod.is_dir():
            continue
        assert mod.name not in RETIRED
        zips = sorted((mod / 'dist').glob('*.zip'))
        assert len(zips) <= 1, mod
        for path in zips:
            data = path.read_bytes()
            sidecar = path.with_suffix('.zip.sha256')
            assert sidecar.read_text('utf-8-sig').split()[0].lower() == sha(data), path
            with zipfile.ZipFile(path) as z:
                assert z.testzip() is None
                entries = {n: sha(z.read(n)) for n in z.namelist() if not n.endswith('/')}
            packages.append({'mod': mod.name, 'path': str(path.relative_to(ROOT)), 'sha256': sha(data), 'entries': entries})
        source = mod / 'src/game-2949'
        if source.is_dir():
            sources[mod.name] = {str(p.relative_to(source)).replace('\\', '/'): sha(p.read_bytes())
                                 for p in sorted(source.rglob('*')) if p.is_file()}
    save('BASELINE.json', {
        'game_build': '1.0.0.2976', 'game_sha256': EXPECTED,
        'game_size': GAME.stat().st_size, 'image_size': pe.OPTIONAL_HEADER.SizeOfImage,
        'packages': packages, 'source_2949': sources,
        'scope': 'current deliveries only; retired projects excluded',
    })

    rows = []
    for kind, filename, items in (
        ('hook', 'HOOK-RANGES.json', 'hooks'),
        ('guard', 'GUARD-CHECKS.json', 'checks'),
    ):
        saved = json.loads((ROOT / 'research/update-2949' / filename).read_text('utf-8'))[items]
        for item in saved:
            if item['mod'] in RETIRED:
                continue
            address = int(item['rva'], 16)
            expected = bytes.fromhex(item['native_bytes'] if kind == 'hook' else item['bytes'])
            current = pe.get_data(address, len(expected))
            rows.append({'kind': kind, 'mod': item['mod'], 'rva_2949': item['rva'],
                         'old_bytes': expected.hex(), 'current_bytes_at_old_rva': current.hex(),
                         'same_at_old_rva': current == expected})
    counts = defaultdict(Counter)
    for row in rows:
        counts[row['mod']][row['kind'] + ('_same' if row['same_at_old_rva'] else '_changed')] += 1
    save('CODE-PREFLIGHT.json', {
        'game_sha256': EXPECTED, 'compared_to': 'saved 2949 native byte evidence',
        'counts_by_mod': {k: dict(v) for k, v in sorted(counts.items())},
        'checks': rows,
        'interpretation': 'matching bytes at an old RVA do not establish function or structure compatibility',
    })
    executable = [(s.VirtualAddress, s.get_data()) for s in pe.sections
                  if s.Characteristics & 0x20000000]
    anchors = []
    for row in rows:
        original = bytes.fromhex(row['old_bytes'])
        if len(original) < 16:
            continue
        hits = []
        for start, data in executable:
            cursor = 0
            while len(hits) < 5:
                found = data.find(original, cursor)
                if found < 0:
                    break
                hits.append(hex(start + found))
                cursor = found + 1
        anchors.append({'kind': row['kind'], 'mod': row['mod'], 'rva_2949': row['rva_2949'],
                        'length': len(original), 'candidate_rvas_2976': hits,
                        'unique': len(hits) == 1})
    save('EXACT-ANCHORS.json', {'game_sha256': EXPECTED, 'anchors': anchors,
                                'unique': sum(r['unique'] for r in anchors),
                                'scope': 'exact native bytes only; RIP/call displacements and semantics still require review'})
    print(json.dumps({'packages': len(packages), 'sources': len(sources),
                      'checks': len(rows), 'anchors': len(anchors),
                      'unique_anchors': sum(r['unique'] for r in anchors),
                      'counts_by_mod': {k: dict(v) for k, v in sorted(counts.items())}},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
