"""Carry forward the exact 0.5.0 game resources with 0.6.0 metadata."""
from build_resource_mod import ROOT, json_bytes, load, sha


def main():
    prior_root = ROOT / 'build/visione-runtime-0.5.0/resources'
    prior = load(prior_root / 'BUILD.json')
    files = {n: (prior_root / n).read_bytes() for n in prior['entries'] if n.startswith('files/')}
    assert len(files) == 55
    assert all(sha(data) == prior['entries'][name] for name, data in files.items())
    manifest = load(prior_root / 'manifest.json')
    manifest.update(version='0.6.0', description='0.6.0三位可操控角色装配时替换比吉奥内预制体；资源与0.5.0逐字节相同。')
    entries = dict(files)
    entries['manifest.json'] = json_bytes(manifest)
    entries['modinfo.json'] = json_bytes({'name': '比吉奥内模型替换资源', 'version': '0.6.0'})
    out = ROOT / 'build/visione-runtime-0.6.0/resources'
    for path, data in entries.items():
        target = (out / path).resolve()
        assert target.is_relative_to(out.resolve())
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    report = dict(prior, entries={n: sha(b) for n, b in entries.items()}, game_files_written=False)
    (out / 'BUILD.json').write_bytes(json_bytes(report))
    assert report['mapping'] == prior['mapping'] and len(report['mapping']) == 40
    print('0.6.0 resource metadata prepared; all 55 game resource bytes unchanged')


if __name__ == '__main__':
    main()
