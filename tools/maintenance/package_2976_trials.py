"""Package pinned 2976 ASI trials inside each Mod; never deploy to the game."""

from pathlib import Path
import hashlib
import json
import zipfile


ROOT = Path(__file__).resolve().parents[2]
GAME_SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
SPECS = [
    ('滑翔弓模型闪现修复', '滑翔弓模型修复', 'GongMoXingXiuFu'),
    ('火枪免装弹', '火枪免装弹', 'HuoQiangMianZhuangDan'),
    ('冥想功能', '冥想', 'MingXiang'),
    ('取消收武器警惕状态', '取消收武器警戒', 'QuXiaoJingJieZhuangTai'),
    ('提灯按需显示', '提灯按需隐藏', 'TiDengYinCang'),
    ('无限生存与风雨项链零冷却', '无限生存', 'ShengCunHeLengQue'),
    ('猫猫', '猫猫', 'MaoMao'),
    ('技能升级解限和派遣任务要求解除', '全技能满级与派遣解限', 'JiNeng'),
    ('马上武器安放', '马上武器安放', 'MaShangWuQiAnFang'),
    ('比吉奥内模型替换', '比吉奥内模型替换', 'BiJiAoNeiTiHuan'),
    ('寻路', '寻路', 'XunLu'),
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def package_one(folder, name, stem):
    mod = ROOT / 'mods' / folder
    if folder == '寻路':
        version = '0.1.2'
        build = mod / 'build/game-2976'
        validation = json.loads((mod / 'research/update-2976/VALIDATION.json').read_text('utf-8'))
        assert validation['offline_passed'] and all(x['pass'] for x in validation['checks'])
        assert validation['game_sha256'] == GAME_SHA
        expected = validation['asi_sha256']
    else:
        build = mod / 'build/game-2976'
        record = json.loads((build / 'BUILD.json').read_text('utf-8'))
        version = record['version']
        assert record['game_build'] == '1.0.0.2976'
        assert record['game_sha256'] == GAME_SHA
        assert record['gameplay_verified'] is False and record['deployed'] is False
        expected = record['asi_sha256']
        if folder == '冥想功能':
            guards = json.loads((mod / 'research/update-2976/SOURCE-GUARDS.json').read_text('utf-8'))
            live = json.loads((mod / 'research/update-2976/LIVE-READONLY.json').read_text('utf-8'))
            assert guards['checks'] >= 75 and not guards['failures']
            assert all(x['pass'] for x in live['samples'])
    asi = (build / (stem + '.asi')).read_bytes()
    assert digest(asi) == expected
    delivery = ROOT / '安装包'
    current = delivery / f'{name}-{version}-2976-测试-DMM.zip'
    previous = [current] if current.exists() else list((mod / 'dist').glob('*2949-DMM.zip'))
    assert len(previous) == 1, (folder, previous)
    assert previous[0].with_suffix('.zip.sha256').read_text('utf-8-sig').split()[0] == digest(previous[0].read_bytes())
    with zipfile.ZipFile(previous[0]) as source:
        assert source.testzip() is None
        names = source.namelist()
        assert len(names) == len(set(names))
        assert stem + '.asi' in names
        entries = {item: source.read(item) for item in names if not item.endswith('/')}
    entries[stem + '.asi'] = asi
    if folder == '寻路':
        entries[stem + '.ini'] = (build / (stem + '.ini')).read_bytes()
    for item in list(entries):
        if item.startswith('Resources/') or item.endswith(('.asi', '.ini')):
            continue
        if item not in ('THIRD_PARTY_NOTICES.txt', 'SOURCE-NOTICE.txt', 'STAMINA_MASTER_REFERENCE.txt'):
            entries.pop(item)
    assert all('/' not in item or item.startswith('Resources/') for item in entries)
    assert all('..' not in item.split('/') and '\\' not in item for item in entries)
    assert all(item == stem + '.ini' for item in entries if item.lower().endswith('.ini'))
    assert sum(item.endswith('.asi') for item in entries) == 1
    if 'Resources/manifest.json' in entries:
        manifest = json.loads(entries['Resources/manifest.json'])
        assert manifest['game_build'] in ('1.0.0.2949', '1.0.0.2976')
        assert manifest['file_count'] == len(manifest['files'])
        expected_resources = {'Resources/files/' + item['path'] for item in manifest['files']}
        assert expected_resources == {item for item in entries if item.startswith('Resources/files/')}
        for item in manifest['files']:
            data = entries['Resources/files/' + item['path']]
            assert len(data) == item['size'] and digest(data) == item['sha256']
        manifest['game_build'] = '1.0.0.2976'
        manifest['version'] = version
        manifest['description'] = f'{name} {version}，2976 联合测试；游戏内效果待验收。'
        entries['Resources/manifest.json'] = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    guide = (f'{name} {version} / 游戏 1.0.0.2976 联合测试包\n'
             '当前仅完成离线与只读检查；实际加载和游戏效果待验收。\n'
             '在 DMM 停用同功能旧版，只启用本包，挂载后由用户自行重启游戏。\n'
             '本包由助手保存在项目目录，未写入游戏目录。\n'
             f'ASI：{stem}.asi；若有 INI，必须与 ASI 同名并置于同目录。\n'
             '测试完若出现异常，保留运行日志并反馈场景；撤销时在 DMM 停用并重新挂载。\n'
             '详细功能和限制见项目内此 Mod 的 README.md。\n')
    entries['使用说明.txt'] = guide.encode('utf-8-sig')
    destination = current
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = destination.with_suffix('.zip.pending')
    with zipfile.ZipFile(pending, 'w', zipfile.ZIP_DEFLATED) as output:
        for item in sorted(entries):
            info = zipfile.ZipInfo(item, date_time=(2026, 9, 23, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(info, entries[item])
    with zipfile.ZipFile(pending) as checked:
        assert checked.testzip() is None and set(checked.namelist()) == set(entries)
        assert all(checked.read(item) == data for item, data in entries.items())
    pending.replace(destination)
    package_sha = digest(destination.read_bytes())
    sidecar = destination.with_suffix('.zip.sha256')
    sidecar.write_text(package_sha + '  ' + destination.name + '\n', encoding='utf-8')
    assert sidecar.read_text('utf-8').split()[0] == digest(destination.read_bytes())
    return {'mod': folder, 'name': name, 'version': version,
            'package': str(destination.relative_to(ROOT)).replace('\\', '/'),
            'sha256': package_sha, 'asi_sha256': expected,
            'entries': {item: digest(data) for item, data in entries.items()},
            'gameplay_verified': False, 'deployed': False}


def main():
    hooks = json.loads((ROOT / 'research/update-2976/HOOK-OVERLAP.json').read_text('utf-8'))
    assert len(hooks['resolved_hooks']) == 50 and hooks['unresolved_count'] == 0 and not hooks['overlaps']
    packages = [package_one(*spec) for spec in SPECS]
    resources = {}
    for package in packages:
        for path, sha in package['entries'].items():
            if path.startswith('Resources/files/'):
                assert path not in resources or resources[path] == sha, (path, resources[path], sha)
                resources[path] = sha
    record = {'game_sha256': GAME_SHA, 'count': len(packages), 'packages': packages,
              'resource_path_count': len(resources), 'resource_conflicts': [],
              'status': 'isolated test packages; DMM initialization and game effects pending',
              'game_files_written': False}
    out = ROOT / 'research/update-2976/TEST-PACKAGES.json'
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'count': len(packages), 'packages': [x['package'] for x in packages],
                      'resource_path_count': len(resources)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
