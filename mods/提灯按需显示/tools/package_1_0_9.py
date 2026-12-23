"""Package the 2976 lantern visual fix in the shared delivery directory."""

from pathlib import Path
import hashlib
import json
import zipfile


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
DELIVERY = ROOT / '安装包'
OLD = DELIVERY / '提灯按需隐藏-1.0.8-2976-测试-DMM.zip'
NEW = DELIVERY / '提灯按需隐藏-1.0.9-2976-测试-DMM.zip'
BUILD = MOD / 'build/game-2976-1.0.9'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    record = json.loads((BUILD / 'BUILD.json').read_text('utf-8'))
    assert record['version'] == '1.0.9'
    assert record['game_build'] == '1.0.0.2976'
    assert record['gameplay_verified'] is False and record['deployed'] is False
    asi = (BUILD / 'TiDengYinCang.asi').read_bytes()
    assert sha(asi) == record['asi_sha256']
    assert OLD.with_suffix('.zip.sha256').read_text('utf-8-sig').split()[0] == sha(OLD.read_bytes())
    with zipfile.ZipFile(OLD) as source:
        assert source.testzip() is None
        assert len(source.namelist()) == len(set(source.namelist()))
        entries = {name: source.read(name) for name in source.namelist()}
    assert set(entries) == {'THIRD_PARTY_NOTICES.txt', 'TiDengYinCang.asi', '使用说明.txt'}
    entries['TiDengYinCang.asi'] = asi
    entries['使用说明.txt'] = (
        '提灯按需隐藏 1.0.9 / 游戏 1.0.0.2976 测试包\n'
        '提前按当前挂点更新模型透明度，针对举灯放下时腰部闪现；游戏效果待验收。\n'
        '离线回归与原生入口检查通过，游戏画面仍待验收。\n'
        '在 DMM 停用同功能旧版，只启用本包，挂载后自行重启游戏。\n'
        '撤销时在 DMM 停用本包并重新挂载；不要在运行中热卸载。\n'
        '本包由助手保存在项目目录，未写入游戏源目录。\n'
    ).encode('utf-8-sig')
    pending = NEW.with_suffix('.zip.pending')
    with zipfile.ZipFile(pending, 'w', zipfile.ZIP_DEFLATED) as output:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 9, 24, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(info, data)
    with zipfile.ZipFile(pending) as check:
        assert check.testzip() is None and set(check.namelist()) == set(entries)
        assert all(check.read(name) == data for name, data in entries.items())
    asi_stems = {Path(n).stem for n in entries if n.endswith('.asi')}
    assert all(Path(n).stem in asi_stems for n in entries if n.endswith('.ini'))
    pending.replace(NEW)
    digest = sha(NEW.read_bytes())
    sidecar = NEW.with_suffix('.zip.sha256')
    sidecar.write_text(f'{digest}  {NEW.name}\n', encoding='utf-8')
    assert sidecar.read_text('utf-8').split()[0] == sha(NEW.read_bytes())
    assert OLD.resolve().parent == DELIVERY.resolve()
    assert NEW.resolve().parent == DELIVERY.resolve()
    OLD.unlink()
    OLD.with_suffix('.zip.sha256').unlink()
    report = {'version': '1.0.9', 'game_build': '1.0.0.2976',
              'asi_sha256': sha(asi), 'zip_sha256': digest,
              'entries': {name: sha(data) for name, data in entries.items()},
              'previous_package_removed_after_validation': True,
              'gameplay_verified': False, 'game_files_written': False}
    out = MOD / 'research/update-2976/DELIVERY-1.0.9.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'package': str(NEW), 'sha256': digest, 'entries': len(entries)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
