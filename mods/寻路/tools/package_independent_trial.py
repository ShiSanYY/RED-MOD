"""Package and verify the independent 2976 route test build only."""

from pathlib import Path
import hashlib
import json
import shutil
import sys
import zipfile

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
GAME = Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
EXPECTED_GAME = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
EXPECTED_ROADS = '16de1f0d0051f18fee381e7196ae44a9c63dd47281faf65a05ebdec2a0e048f5'
SOURCE_ASI = MOD / 'build/standalone/XunLu-independent-prototype.asi'
SOURCE_ROADS = MOD / 'build/standalone/roads-2976.bin'
STAGE = MOD / 'build/standalone/delivery-0.2.1'
OUT = ROOT / '安装包/寻路-0.2.1-2976-测试-DMM.zip'
REPORT = MOD / 'research/standalone-2976/TEST-DELIVERY-0.2.1.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if digest(GAME) != EXPECTED_GAME or digest(SOURCE_ROADS) != EXPECTED_ROADS:
    raise SystemExit('2976 game or independent road graph changed')
if not SOURCE_ASI.is_file() or SOURCE_ASI.stat().st_size < 100000:
    raise SystemExit('independent ASI missing or implausibly small')
if b'CrimsonRoute.asi' in SOURCE_ASI.read_bytes():
    raise SystemExit('old binary dependency reference found')
if SOURCE_ASI.read_bytes().find(SOURCE_ROADS.read_bytes()) < 0:
    raise SystemExit('exact verified road graph is not embedded in ASI')
STAGE.mkdir(parents=True, exist_ok=True)
asi = STAGE / 'XunLu.asi'
notice = STAGE / '使用说明.txt'
shutil.copyfile(SOURCE_ASI, asi)
notice.write_text(
    '寻路独立版 0.2.1 / 游戏构建 2976 / 测试包\n'
    '道路数据已内置，只需本包中的 XunLu.asi；DMM 不需要额外放置道路数据文件。\n'
    '此包需要在游戏内验收，目前不能视为正式版。\n'
    '在 DMM 停用旧寻路 XunLu、原 CrimsonRoute 和同类寻路包；导入此 ZIP、启用并挂载，然后自行重启游戏。不要同时启用旧包。\n'
    '在大地图设置目标：道路段应为青色实线，当前位置至道路起点、最近道路终点至目标均为白色细虚线。关闭地图后检查左下角小地图；取消目标后线应清除。\n'
    '细虚线仅提示方向，不保证直线可通行。小地图测试布局限 2560×1440；其他分辨率会安全隐藏小地图路线。\n'
    '若看不到线，请保留 %LOCALAPPDATA%\\XunLu\\XunLu.log；告知大地图、小地图分别的表现。\n'
    '撤销：DMM 停用此包、重新挂载并自行重启游戏。\n',
    encoding='utf-8')
entries = [asi, notice]
OUT.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUT, 'w', compression=zipfile.ZIP_DEFLATED,
                     compresslevel=9) as archive:
    for item in entries:
        archive.write(item, item.name)
with zipfile.ZipFile(OUT) as archive:
    assert archive.namelist() == [item.name for item in entries]
    assert archive.testzip() is None
    for item in entries:
        assert hashlib.sha256(archive.read(item.name)).hexdigest() == digest(item)
package_sha = digest(OUT)
sidecar = OUT.with_suffix('.zip.sha256')
sidecar.write_text(f'{package_sha}  {OUT.name}\n', encoding='utf-8')
assert sidecar.read_text(encoding='utf-8').split()[0] == digest(OUT)
report = {'status': 'offline_verified_game_visual_pending',
          'game_exe_sha256': EXPECTED_GAME,
          'test_package': str(OUT), 'package_sha256': package_sha,
          'sidecar': str(sidecar),
          'entries': {item.name: {'size': item.stat().st_size,
                                  'sha256': digest(item)} for item in entries},
          'crc_and_entry_sha256_verified': True,
          'runtime_dependency_on_old_crimsonroute': False,
          'road_graph_embedded_in_asi_exact': True,
          'game_loaded': False,
          'scope': 'big/minimap road solid line and two thin dashed connectors',
          'known_limits': ['game visual pending',
                           'minimap layout guarded to 2560x1440',
                           'minimap menu visibility uses cursor-hidden gate pending validation']}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                  encoding='utf-8')
print(json.dumps({'package': str(OUT), 'sha256': package_sha,
                  'entries': list(report['entries'])}, ensure_ascii=False))
