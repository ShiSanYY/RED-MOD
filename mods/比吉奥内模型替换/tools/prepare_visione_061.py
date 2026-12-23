"""Use the original, catalogued source mesh; avoid private PAC load on save entry."""
from build_resource_mod import ROOT, json_bytes, load, sha, rewrite_paths, decode_prefab_binary

VERSION = '0.6.1'
SOURCE = 'character/model/2_mon/cd_m0001_00_twofeet/cd_m0001_00_skullknight/'
REPLACE = {
    SOURCE + 'bjan_frozen_helmet.pac': SOURCE + 'cd_m0001_00_skullknight_hel_0003.pac',
    SOURCE + 'bjan_frozen_helmet_acc.pac': SOURCE + 'cd_m0001_00_skullknight_hel_0003_01.pac',
}


def main():
    prior_root = ROOT / 'build/visione-runtime-0.6.0/resources'
    prior = load(prior_root / 'BUILD.json')
    files = {name: (prior_root / name).read_bytes()
             for name in prior['entries'] if name.startswith('files/')}
    assert len(files) == 55
    assert all(sha(data) == prior['entries'][name] for name, data in files.items())
    changed = 0
    for name, data in list(files.items()):
        if not name.endswith('.prefab'):
            continue
        strings = {s.text for s in decode_prefab_binary(data).resource_strings()}
        replacements = {old: new for old, new in REPLACE.items() if old in strings}
        assert replacements, name
        updated = rewrite_paths(data, replacements)
        final_strings = {s.text for s in decode_prefab_binary(updated).resource_strings()}
        assert not any(old in final_strings for old in REPLACE)
        files[name] = updated
        changed += 1
    assert changed == 40
    discarded = [name for name in files
                 if '/bjan_frozen_helmet' in name and name.endswith(('.pac', '.pac_xml'))]
    assert len(discarded) == 4
    for name in discarded:
        del files[name]
    assert len(files) == 51
    manifest = load(prior_root / 'manifest.json')
    manifest.update(version=VERSION, file_count=len(files),
                    description='三位主角验证版：沿用游戏原版已登记头盔模型，避免私有PAC读取崩溃；固定染色待恢复。')
    manifest['files'] = [dict(row, size=len(files['files/' + row['path']]),
                              sha256=sha(files['files/' + row['path']]))
                         for row in manifest['files'] if 'files/' + row['path'] in files]
    manifest['new_paths'] = [path for path in manifest['new_paths']
                             if not path.startswith(('character/model/', 'character/modelproperty/'))]
    entries = dict(files)
    entries['manifest.json'] = json_bytes(manifest)
    entries['modinfo.json'] = json_bytes({'name': '比吉奥内模型替换资源', 'version': VERSION})
    out = ROOT / 'build/visione-runtime-0.6.1/resources'
    for name, data in entries.items():
        target = (out / name).resolve()
        assert target.is_relative_to(out.resolve())
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    report = dict(prior, entries={name: sha(data) for name, data in entries.items()},
                  game_files_written=False)
    (out / 'BUILD.json').write_bytes(json_bytes(report))
    print('0.6.1 prepared: 40 prefabs use original model paths; 4 private model assets removed')


if __name__ == '__main__':
    main()
