"""Compare current original resources with saved 2949 evidence; game read only."""

from collections import defaultdict
from pathlib import Path
import dataclasses
import hashlib
import json
import sys


ROOT = Path(__file__).resolve().parents[2]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert')
sys.path[:0] = [str(ROOT / 'mods/冥想功能/tools'),
                str(ROOT / 'mods/冥想功能/research/third_party/crimson-desert-unpacker/python')]
from pamt_readonly import parse_pamt
from paz_crypto import decrypt, lz4_decompress


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    assert sha((GAME / 'bin64/CrimsonDesert.exe').read_bytes()) == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
    wanted = defaultdict(list)
    for mod in (ROOT / 'mods').iterdir():
        record = mod / 'research/update-2949/RESOURCES.json'
        if not record.exists():
            continue
        for row in json.loads(record.read_text('utf-8'))['assets']:
            wanted[row['path']].append((mod.name, row['sha256']))
    groups = defaultdict(set)
    for path in wanted:
        group, relative = path.split('/', 1)
        groups[group].add(relative)
    found = {}
    indices = {}
    for group, paths in sorted(groups.items()):
        index = GAME / group / '0.pamt'
        indices[group] = sha(index.read_bytes())
        for entry in parse_pamt(index, index.parent):
            if entry.path not in paths:
                continue
            key = group + '/' + entry.path
            assert key not in found and max(entry.comp_size, entry.orig_size) < 64 * 1024 * 1024
            with Path(entry.paz_file).open('rb') as f:
                f.seek(entry.offset)
                data = f.read(entry.comp_size)
            assert len(data) == entry.comp_size
            if entry.flags >> 20 == 3:
                data = decrypt(data, Path(entry.path).name)
            else:
                assert entry.flags >> 20 == 0
            if entry.comp_size != entry.orig_size:
                assert (entry.flags >> 16) & 15 == 2
                data = lz4_decompress(data, entry.orig_size)
            assert len(data) == entry.orig_size
            found[key] = (dataclasses.asdict(entry), data)
    output = defaultdict(list)
    for path, owners in wanted.items():
        current = found.get(path)
        for name, old_hash in owners:
            row = {'path': path, 'old_sha256': old_hash, 'present': current is not None}
            if current:
                info, data = current
                row.update(sha256=sha(data), same=sha(data) == old_hash,
                           archive=info['paz_file'], offset=info['offset'], size=len(data))
                if not row['same']:
                    target = ROOT / 'mods' / name / 'research/update-2976/assets' / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
            output[name].append(row)
    for name, rows in output.items():
        dest = ROOT / 'mods' / name / 'research/update-2976/RESOURCES.json'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps({'game_sha256': '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7',
                                    'indices': indices, 'assets': rows}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    summary = {name: {'total': len(rows), 'same': sum(r.get('same', False) for r in rows),
                      'changed': sum(r.get('present', False) and not r.get('same', False) for r in rows),
                      'missing': sum(not r['present'] for r in rows)} for name, rows in output.items()}
    target = ROOT / 'research/update-2976/RESOURCE-AUDIT.json'
    target.write_text(json.dumps({'indices': indices, 'summary': summary}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
