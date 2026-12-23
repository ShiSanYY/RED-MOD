"""Add the actual Card_Vision_Helm prefab to the isolated runtime resources."""
from dataclasses import replace
import hashlib
from pathlib import Path

from build_resource_mod import ROOT, decode_prefab_binary, json_bytes, load, rewrite_paths, sha, walk_is_determined
from build_player_mod import TABLE
from pappt import encode, parse

VERSION = '0.5.0'
SOURCE = 'cd_phm_00_hel_00_0451_dd'
TARGET = 'bjan_cd_phm_00_hel_00_0451_dd_bjanhelm'
FOLDER = '1_pc/01_phm/armor/13_hel'
PREFAB = f'character/bin__/prefab/{FOLDER}/{TARGET}.prefab'
ICON = 'ui/texture/icon/itemicon_prefab_cd_phm_00_hel_00_0451.dds'
OLD_MODEL = 'character/model/1_pc/1_phm/armor/13_hel/cd_phm_00_hel_00_0451.pac'
FROZEN_MODEL = 'character/model/2_mon/cd_m0001_00_twofeet/cd_m0001_00_skullknight/bjan_frozen_helmet.pac'


def main():
    baseline = ROOT / 'build/actor-runtime/resources'
    prior = load(baseline / 'BUILD.json')
    payload = {p[6:]: (baseline / p).read_bytes() for p in prior['entries'] if p.startswith('files/')}
    assert all(sha(payload[p[6:]]) == digest for p, digest in prior['entries'].items() if p.startswith('files/'))
    original_path = f'character/bin__/prefab/{FOLDER}/{SOURCE}.prefab'
    original_file = ROOT / 'research/assets' / original_path
    original = original_file.read_bytes()
    extraction = next(x for x in load(ROOT / 'research/extractions.json') if x['path'] == original_path)
    assert sha(original) == extraction['sha256'] and walk_is_determined(original)
    doc = decode_prefab_binary(original)
    assert [(o.name, o.component_type) for o in doc.objects] == [('CD_Helm', 'SkinnedMeshComponent')]
    assert [s.text for s in doc.resource_strings() if s.text.endswith('.pac')] == [OLD_MODEL]
    assert FROZEN_MODEL in payload and TARGET not in {p.name.removesuffix('.prefab') for p in map(Path, payload)}
    rewritten = rewrite_paths(original, {OLD_MODEL: FROZEN_MODEL})
    assert rewrite_paths(rewritten, {FROZEN_MODEL: OLD_MODEL}) == original
    identity = hashlib.sha256(PREFAB.encode('ascii')).digest()[:8]
    assert identity != original[6:14]
    rewritten = rewritten[:6] + identity + rewritten[14:]
    assert walk_is_determined(rewritten)
    revised = decode_prefab_binary(rewritten)
    assert [(o.name, o.component_type) for o in revised.objects] == [('CD_Helm', 'SkinnedMeshComponent')]
    assert [s.text for s in revised.resource_strings() if s.text.endswith('.pac')] == [FROZEN_MODEL]
    payload[PREFAB] = rewritten
    icon_source = 'ui/texture/icon/itemicon_prefab_cd_phm_00_hel_00_0354_c.dds'
    assert payload[icon_source].startswith(b'DDS ')
    payload[ICON] = payload[icon_source]

    old_rows, groups = parse(payload[TABLE])
    original_rows, original_groups = parse((ROOT / 'research/assets' / TABLE).read_bytes())
    assert groups == original_groups and old_rows[:len(original_rows)] == original_rows
    source_row = next(r for r in original_rows if r.name == SOURCE)
    assert source_row.folder == FOLDER and source_row.parts == (('CD_Helm', 1),)
    assert all(r.name != TARGET for r in old_rows)
    new_row = replace(source_row, name=TARGET)
    payload[TABLE] = encode(old_rows + [new_row], groups)
    assert parse(payload[TABLE]) == (old_rows + [new_row], groups)

    manifest = load(baseline / 'manifest.json')
    manifest.update(version=VERSION, file_count=len(payload), description='0.5.0仅克里夫运行时版；包含实际Card_Vision_Helm的0451预制体及图标。')
    new_prefix = f'character/bin__/prefab/{FOLDER}/'
    if new_prefix not in manifest['new_paths']:
        manifest['new_paths'].append(new_prefix)
    old_metadata = {r['path']: r for r in manifest['files']}
    metadata = {
        PREFAB: {'path': PREFAB, 'package_group': '0009', 'format': 'prefab'},
        ICON: {'path': ICON, 'package_group': '0012', 'format': 'dds'},
    }
    manifest['files'] = [dict(old_metadata.get(p, metadata.get(p)), size=len(b), sha256=sha(b)) for p, b in sorted(payload.items())]
    assert len(manifest['files']) == len(payload) == 55
    entries = {'files/' + p: b for p, b in payload.items()}
    entries['manifest.json'] = json_bytes(manifest)
    entries['modinfo.json'] = json_bytes({'name': '比吉奥内模型替换资源', 'version': VERSION})
    output = ROOT / 'build/visione-runtime-0.5.0/resources'
    for path, data in entries.items():
        dest = (output / path).resolve()
        assert dest.is_relative_to(output.resolve())
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    mapping = [*prior['mapping'], [SOURCE, TARGET]]
    assert len(mapping) == 40 and len({a for a, _ in mapping}) == 40
    (output / 'BUILD.json').write_bytes(json_bytes({
        'entries': {p: sha(b) for p, b in entries.items()},
        'mapping': mapping,
        'original_records': len(original_rows),
        'new_records': len(old_rows) - len(original_rows) + 1,
        'game_files_written': False,
        'actual_item_id': 5747,
        'actual_item_name': 'Card_Vision_Helm',
    }))
    print('Prepared actual Visione 0451 prefab + icon; 40 mappings, 55 resources')


if __name__ == '__main__':
    main()
