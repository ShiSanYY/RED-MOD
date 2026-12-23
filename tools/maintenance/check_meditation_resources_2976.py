"""Check current campfire key and changed native dance sequence structures."""

from pathlib import Path
import importlib.util
import json
import struct


ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'mods/冥想功能'
CURRENT = MOD / 'research/update-2976/assets'
PRIOR = MOD / 'research/update-2949/assets'
PATH = '0008/gamedata/binarystaticinfo__/bin'


def main():
    h = (CURRENT / PATH / 'gimmickinfo.staticinfoheader').read_bytes()
    b = (CURRENT / PATH / 'gimmickinfo.staticinfobody').read_bytes()
    count = struct.unpack_from('<H', h)[0]
    prefix = len(h) - count * 8
    assert prefix in (2, 4)
    entries = [struct.unpack_from('<II', h, prefix + i * 8) for i in range(count)]
    assert [o for _, o in entries] == sorted({o for _, o in entries})
    target = []
    for i, (key, offset) in enumerate(entries):
        record = b[offset:entries[i + 1][1] if i + 1 < count else len(b)]
        if key == 0xf4f2d and b'/object/cd_gimmick/00_common/craft/gimmick_craft_cook_campfire_05.prefab' in record:
            target.append({'ordinal': i, 'key': hex(key), 'offset': offset, 'record_size': len(record)})
    assert len(target) == 1

    tool = ROOT / 'archive/retired-mods/劲法颜色调整/tools/inspect_sequences.py'
    spec = importlib.util.spec_from_file_location('historical_sequence_reader', tool)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    changed = []
    for asset in sorted((CURRENT / '0014/sequencer/binary__/baseseq/contents').glob('cd_seq_skill_learned_sword*.paseq')):
        relative = asset.relative_to(CURRENT)
        old = (PRIOR / relative).read_bytes()
        new = asset.read_bytes()
        old_header = module.header(old)
        new_header = module.header(new)
        differences = [i for i, (a, c) in enumerate(zip(old, new)) if a != c]
        changed.append({'path': relative.as_posix(), 'old_size': len(old), 'new_size': len(new),
                        'header_equal': old_header == new_header,
                        'different_bytes_in_shared_length': len(differences),
                        'all_changes_within_blob': all(new_header['blob'] + 16 <= i < new_header['blob'] + 16 + new_header['length'] for i in differences)})
    assert len(changed) == 5
    report = {'campfire': target[0], 'prior_campfire_ordinal': 12828,
              'native_sequences': changed, 'gameplay_verified': False,
              'scope': 'structure/identity only; body meanings and visuals require separate review'}
    out = MOD / 'research/update-2976/RESOURCE-SEMANTICS.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
