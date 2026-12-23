"""Prepare isolated visual assets, NOT an installable release or runtime hook.

Never overwrite shared models. Archive mounting and prefab registration remain
separate engine integration gates; mere presence of private files is insufficient.
"""
import hashlib
from pathlib import Path
from build_resource_mod import ROOT, load, sha, json_bytes, rewrite_paths, decode_prefab_binary, walk_is_determined

def main():
    baseline = ROOT / 'build/resource-0.1.0'
    previous = load(baseline / 'BUILD.json')
    out = ROOT / 'build/player-only/resources'
    prior_files = load(out/'BUILD.json')['entries'] if (out/'BUILD.json').exists() else {}
    rows = load(ROOT / 'research/target-resources.json')
    prefab_paths = sorted(x['path'] for x in rows if x['path'].endswith('.prefab'))
    assert len(prefab_paths) == 40
    frozen = ROOT / 'build/frozen-input'
    snapshot = load(frozen / 'snapshot.json')
    source_models = [x for x in snapshot['assets'] if x['path'].endswith('.pac')]
    private_model = 'character/model/bijiaoneitihuan/frozen/'
    private_material = 'character/modelproperty/bijiaoneitihuan/frozen/'
    private_prefab = 'character/bin__/prefab/bijiaoneitihuan/frozen/'
    payload, mappings = {}, []
    for asset in source_models:
        data = (frozen / 'assets' / asset['path']).read_bytes()
        assert sha(data) == asset['sha256']
        stem = 'helmet_acc' if asset['path'].endswith('_0003_01.pac') else 'helmet'
        payload[private_model + stem + '.pac'] = data
        name = Path(asset['path']).stem + '.pac_xml'
        data = (ROOT / 'build/fixed-materials' / name).read_bytes()
        assert sha(data) == load(ROOT / 'build/fixed-materials/BUILD.json')['files'][name]
        payload[private_material + stem + '.pac_xml'] = data
    for path in prefab_paths:
        data = (baseline / 'files' / path).read_bytes()
        assert sha(data) == previous['entries']['files/' + path]
        doc = decode_prefab_binary(data)
        refs = [s.text for s in doc.resource_strings() if s.text.endswith('.pac')]
        assert len(refs) == 2
        changes = dict(zip(refs, [private_model + 'helmet.pac', private_model + 'helmet_acc.pac']))
        rewritten = rewrite_paths(data, changes)
        assert rewrite_paths(rewritten, {v:k for k,v in changes.items()}) == data
        target = private_prefab + 'bjan_' + Path(path).name
        assert target not in payload
        # Private serialized identity: do not alias the original prefab's identifiers.
        identity = hashlib.sha256(target.encode('ascii')).digest()[:8]
        assert identity != data[6:14]
        rewritten = rewritten[:6] + identity + rewritten[14:]
        assert walk_is_determined(rewritten)
        payload[target] = rewritten
        mappings.append(dict(original_path=path, original_name=Path(path).stem,
                             private_path=target, private_name=Path(target).stem,
                             serialized_identity=identity.hex(), roundtrip=True))
    original_paths = {x['path'] for x in load(ROOT / 'research/asset-index.json')}
    assert not (set(payload) & original_paths), 'Private assets must not overwrite any original game resource'
    assert len(set(x['serialized_identity'] for x in mappings)) == 40
    assert len(payload) == 44
    entries = {}
    for path, data in sorted(payload.items()):
        dest = (out / 'files' / path).resolve()
        assert dest.is_relative_to(out.resolve())
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        entries[path] = dict(sha256=sha(data), size=len(data))
    report = dict(status='private_assets_prepared_NOT_installable', game_files_written=False,
        protagonists=['kliff','damiane','oongka'], global_model_overrides=0,
        entries=entries, prefab_mappings=mappings,
        gates=['Private prefab registration and loading not verified',
               'Assembly/teardown runtime integration incomplete',
               'Per-character dye processing must preserve frozen material parameters',
               'Inventory icons retained as a requirement; not included in this research build',
               'Three protagonists, NPC exclusion and special scenes need game acceptance'])
    (out / 'BUILD.json').write_bytes(json_bytes(report))
    for stale in set(prior_files) - set(entries):
        dest = (out/'files'/stale).resolve()
        assert dest.is_relative_to((out/'files').resolve())
        if dest.exists():
            assert sha(dest.read_bytes()) == prior_files[stale]['sha256']
            dest.unlink()
    assert {p.relative_to(out/'files').as_posix() for p in (out/'files').rglob('*') if p.is_file()} == set(entries)
    print('44 private assets; 40 prefab round-trips; zero original paths overwritten; NOT installable')

if __name__ == '__main__': main()
