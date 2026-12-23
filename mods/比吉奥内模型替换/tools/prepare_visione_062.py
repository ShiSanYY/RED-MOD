"""Remove the unrelated Card_Vision_Helm (5747) from the character-only runtime."""
from build_resource_mod import ROOT, json_bytes, load, sha
from build_player_mod import TABLE
from pappt import encode, parse

VERSION = '0.6.2'
WRONG_SOURCE = 'cd_phm_00_hel_00_0451_dd'
WRONG_TARGET = 'bjan_cd_phm_00_hel_00_0451_dd_bjanhelm'
WRONG_PREFAB = 'character/bin__/prefab/1_pc/01_phm/armor/13_hel/' + WRONG_TARGET + '.prefab'
WRONG_ICON = 'ui/texture/icon/itemicon_prefab_cd_phm_00_hel_00_0451.dds'


def main():
    prior_root = ROOT / 'build/visione-runtime-0.6.1/resources'
    prior = load(prior_root / 'BUILD.json')
    files = {name[6:]: (prior_root / name).read_bytes()
             for name in prior['entries'] if name.startswith('files/')}
    assert len(files) == 51
    assert all(sha(data) == prior['entries']['files/' + name] for name, data in files.items())
    assert WRONG_PREFAB in files and WRONG_ICON in files
    files.pop(WRONG_PREFAB)
    files.pop(WRONG_ICON)

    rows, groups = parse(files[TABLE])
    original, original_groups = parse((ROOT / 'research/assets' / TABLE).read_bytes())
    assert rows[:len(original)] == original and groups == original_groups
    assert len(rows) == len(original) + 40
    assert rows[-1].name == WRONG_TARGET
    assert next(row for row in original if row.name == WRONG_SOURCE)
    files[TABLE] = encode(rows[:-1], groups)
    assert parse(files[TABLE]) == (rows[:-1], groups)

    mapping = [pair for pair in prior['mapping'] if pair[0] != WRONG_SOURCE]
    assert len(mapping) == 39 and all(pair[1] != WRONG_TARGET for pair in mapping)
    assert len(files) == 49

    manifest = load(prior_root / 'manifest.json')
    manifest.update(version=VERSION, file_count=len(files),
                    description='三位主角比吉奥内0354系列；排除误认的Card_Vision_Helm/0451。')
    manifest['new_paths'] = [prefix for prefix in manifest['new_paths']
                             if prefix != 'character/bin__/prefab/1_pc/01_phm/armor/13_hel/']
    manifest['files'] = [dict(row, size=len(files[row['path']]), sha256=sha(files[row['path']]))
                         for row in manifest['files'] if row['path'] in files]
    entries = {'files/' + name: data for name, data in files.items()}
    entries['manifest.json'] = json_bytes(manifest)
    entries['modinfo.json'] = json_bytes({'name': '比吉奥内模型替换资源', 'version': VERSION})
    out = ROOT / 'build/visione-runtime-0.6.2/resources'
    for name, data in entries.items():
        target = (out / name).resolve()
        assert target.is_relative_to(out.resolve())
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    report = dict(prior, entries={name: sha(data) for name, data in entries.items()},
                  mapping=mapping, new_records=39, game_files_written=False)
    report.pop('actual_item_id', None)
    report.pop('actual_item_name', None)
    (out / 'BUILD.json').write_bytes(json_bytes(report))
    print('0.6.2 prepared: 39 intended prefab mappings, 49 resources, no 0451 private target')


if __name__ == '__main__':
    main()
