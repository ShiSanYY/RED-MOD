"""Inventory native road/navigation resources; read the game archives only."""

from collections import Counter
from pathlib import Path
import hashlib
import json
import sys


MOD = Path(__file__).resolve().parents[1]
ROOT = Path('E:/Steam/steamapps/common/Crimson Desert')
sys.path.insert(0, str(MOD.parents[0] / '冥想功能/tools'))
from pamt_readonly import parse_pamt


def main():
    suffixes = ('.road', '.roadsector', '.nav')
    rows = []
    indexes = []
    for folder in sorted(ROOT.iterdir()):
        index = folder / '0.pamt'
        if not folder.is_dir() or not index.is_file():
            continue
        raw = index.read_bytes()
        indexes.append({'archive': folder.name, 'sha256': hashlib.sha256(raw).hexdigest()})
        for entry in parse_pamt(index, folder):
            lower = entry.path.lower()
            if not lower.endswith(suffixes):
                continue
            rows.append({'path': entry.path, 'archive': folder.name,
                         'paz': Path(entry.paz_file).name, 'offset': entry.offset,
                         'compressed_size': entry.comp_size,
                         'original_size': entry.orig_size, 'flags': entry.flags})
    report = {'game_exe_sha256': hashlib.sha256((ROOT / 'bin64/CrimsonDesert.exe').read_bytes()).hexdigest(),
              'read_only': True, 'index_hashes': indexes,
              'counts_by_extension': dict(Counter(Path(x['path']).suffix.lower() for x in rows)),
              'rows': rows}
    output = MOD / 'research/standalone-2976/GAME-ROAD-INVENTORY.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'count': len(rows), 'by_extension': report['counts_by_extension'],
                      'examples': rows[:12]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
