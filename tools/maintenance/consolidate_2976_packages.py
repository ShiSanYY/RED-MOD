"""Verify the shared 2976 delivery folder, then remove superseded package copies."""

from pathlib import Path
import hashlib
import json
import zipfile


ROOT = Path(__file__).resolve().parents[2]
DELIVERY = ROOT / '安装包'
OUT = ROOT / 'research/update-2976/UNIFIED-PACKAGES.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(path, expected=None):
    assert path.resolve().is_relative_to(ROOT.resolve())
    digest = sha(path)
    if expected:
        assert digest == expected, path
    sidecar = path.with_suffix('.zip.sha256')
    assert sidecar.read_text('utf-8-sig').split()[0] == digest, sidecar
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert names and len(names) == len(set(names))
    return digest


def main():
    tests = json.loads((ROOT / 'research/update-2976/TEST-PACKAGES.json').read_text('utf-8'))['packages']
    baseline = json.loads((ROOT / 'research/update-2976/BASELINE.json').read_text('utf-8'))['packages']
    old_by_mod = {item['mod']: item for item in baseline}
    assert len(tests) == 11 and len(old_by_mod) == 13
    current = []
    obsolete = []
    for item in tests:
        target = ROOT / item['package']
        assert target.parent == DELIVERY and '-测试-DMM.zip' in target.name
        current.append({'path': item['package'], 'sha256': verify(target, item['sha256'])})
        old_test = ROOT / 'mods' / item['mod'] / 'build/test-delivery' / target.name.replace('-测试-DMM.zip', '-DMM.zip')
        assert verify(old_test) == item['sha256'], old_test
        obsolete.append(old_test)
        previous = old_by_mod[item['mod']]
        old_formal = ROOT / previous['path']
        assert verify(old_formal, previous['sha256']) == previous['sha256']
        obsolete.append(old_formal)
    for mod, name in [('随机事件', '随机事件-1.0.1-2976-DMM.zip'),
                      ('取消宠物自动拾取', '取消宠物自动拾取-1.1.2-2976-DMM.zip')]:
        target = DELIVERY / name
        release = json.loads((ROOT / 'mods' / mod / 'research/update-2976/DELIVERY.json').read_text('utf-8'))
        assert release['package'] == str(target.relative_to(ROOT)).replace('/', '\\') or release['package'] == str(target.relative_to(ROOT)).replace('\\', '/')
        current.append({'path': str(target.relative_to(ROOT)).replace('\\', '/'),
                        'sha256': verify(target, release['sha256'])})
    assert len(current) == 13
    assert {p.name for p in DELIVERY.iterdir()} == {
        name for row in current for name in (Path(row['path']).name, Path(row['path']).name + '.sha256')}
    removed = []
    for path in obsolete:
        assert path.resolve().is_relative_to((ROOT / 'mods').resolve())
        removed.append({'path': str(path.relative_to(ROOT)).replace('\\', '/'), 'sha256': sha(path)})
        path.unlink()
        path.with_suffix('.zip.sha256').unlink()
    OUT.write_text(json.dumps({'delivery_directory': str(DELIVERY), 'current': current,
                               'removed_superseded_packages': removed, 'game_files_written': False},
                              ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('verified', len(current), 'current packages; removed', len(removed), 'superseded ZIPs')


if __name__ == '__main__':
    main()
