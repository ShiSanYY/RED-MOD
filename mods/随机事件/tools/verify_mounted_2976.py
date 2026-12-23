"""Read the DMM-mounted quest table and verify the six delivered byte changes."""

from pathlib import Path
import hashlib
import json
import sys


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert')
sys.path[:0] = [str(ROOT / 'mods/冥想功能/tools'),
                str(ROOT / 'mods/冥想功能/research/third_party/crimson-desert-unpacker/python')]
from pamt_readonly import parse_pamt
from paz_crypto import decrypt, lz4_decompress


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    exe = GAME / 'bin64/CrimsonDesert.exe'
    assert sha(exe.read_bytes()) == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
    index = GAME / 'dmmsa/0.pamt'
    target = 'gamedata/binarystaticinfo__/bin/questinfo.staticinfobody'
    matches = [entry for entry in parse_pamt(index, index.parent) if entry.path == target]
    assert len(matches) == 1
    entry = matches[0]
    assert entry.orig_size < 8 * 1024 * 1024 and entry.comp_size < 8 * 1024 * 1024
    with Path(entry.paz_file).open('rb') as archive:
        archive.seek(entry.offset)
        mounted = archive.read(entry.comp_size)
    assert len(mounted) == entry.comp_size
    if entry.flags >> 20 == 3:
        mounted = decrypt(mounted, Path(target).name)
    else:
        assert entry.flags >> 20 == 0
    if entry.comp_size != entry.orig_size:
        assert (entry.flags >> 16) & 15 == 2
        mounted = lz4_decompress(mounted, entry.orig_size)
    assert len(mounted) == entry.orig_size
    original = (MOD / 'research/update-2976/questinfo.staticinfobody').read_bytes()
    check = json.loads((MOD / 'research/update-2976/CHECK.json').read_text('utf-8'))
    assert sha(original) == check['baseline_sha256'] and len(original) == len(mounted)
    changes = [i for i, (before, after) in enumerate(zip(original, mounted)) if before != after]
    expected = sorted(row['current_offset'] + row['field_relative_offset'] for row in check['records'])
    assert changes == expected and all((original[i], mounted[i]) == (2, 6) for i in changes)
    report = {'game_sha256': sha(exe.read_bytes()), 'mounted_index_sha256': sha(index.read_bytes()),
              'mounted_archive_sha256': sha(Path(entry.paz_file).read_bytes()),
              'original_body_sha256': sha(original), 'mounted_body_sha256': sha(mounted),
              'changed_offsets': changes, 'changed_count': len(changes),
              'values': [{'key': row['key'], 'before': 2, 'mounted': 6} for row in check['records']],
              'dmm_mount_verified': True, 'game_effect_verified': False,
              'game_files_written': False}
    out = MOD / 'research/update-2976/MOUNTED-VERIFY.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'changed_count': len(changes), 'changed_offsets': changes,
                      'mounted_body_sha256': report['mounted_body_sha256']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
