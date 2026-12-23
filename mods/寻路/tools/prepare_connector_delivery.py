"""Freeze the complete connector build only after both bound validation suites pass."""
from prepare_delivery import ROOT,sha,save
import json,shutil
def main():
    build=ROOT/'build/reuse-0.1.1';research=ROOT/'research/dashed-connector'
    gate=json.loads((research/'VALIDATION.json').read_text('utf8'))
    tests=json.loads((research/'CONNECTOR-TESTS.json').read_text('utf8'))
    digest=sha(build/'XunLu.asi')
    for r in (gate,tests):assert r['offline_passed'] and all(x['passed'] for x in r['checks']) and r['asi_sha256']==digest
    assert gate['ini_sha256']==sha(build/'XunLu.ini')
    assert tests['cpp_sha256']==sha(ROOT/'src/connector.cpp')
    frozen=ROOT/'build/pinyin-release';payload=frozen/'payload'
    old=json.loads((frozen/'INPUT.json').read_text('utf8'))
    if old['version']=='0.1.0':
        snapshot=ROOT/'build/reuse-0.1.0/release-input';snapshot.mkdir(exist_ok=True)
        shutil.copyfile(frozen/'INPUT.json',snapshot/'INPUT.json')
        for p in payload.iterdir():
            if p.suffix=='.txt':shutil.copyfile(p,snapshot/p.name)
        shutil.copyfile(ROOT/'README.md',snapshot/'README.md')
        shutil.copyfile(ROOT/'research/pinyin-release/TEST-DELIVERY.json',snapshot/'TEST-DELIVERY.json')
    for name in ('XunLu.asi','XunLu.ini'):shutil.copyfile(build/name,payload/name)
    readme='''寻路（XunLu）0.1.1 — 游戏2949测试包

新增：当前位置无法正常接入道路时，尝试附近可用道路起点，并复用原算法计算到终点。
当前位置→有效道路起点：细直虚线；道路起点→终点：原正常路线。
仅显示在大小地图。虚线只表示方向，不保证沿直线能走过去。
道路内部的原通行检查保留，不在中间断路处补虚线。
快捷键、世界3D线、自动移动及镜头控制继续禁用。

安装：在DMM停用旧寻路包，导入本ZIP、启用并重新挂载，然后自行重启游戏。
不要同时启用原CrimsonRoute或其他同类寻路Mod。XunLu.asi与XunLu.ini应成对更新。

合并验收（只需本次安装）：
1. 离开道路站在此前不出线的位置，用原生地图操作设道路附近的目标。
2. 大地图应看到人物到道路起点的细虚线，后面保持正常道路路线；缩放/拖动检查对齐。
3. 关闭地图检查小地图，走动/转向后观察补接段是否跟随人物。
4. 回到道路检查正常路线，再换目标、取消目标，确认旧补接段不会残留。
5. 确认其他常用Mod功能正常。

限制：最多检查当前已加载道路图中32个最近候选，仍无有效道路段时不编造路线。
封装前已完成原生机器码模拟及绘制调用回归；新版本Windows实际加载、完整路线发布、
GPU最终画面和游戏内组合仍待本轮验收，不能把离线结果当作游戏实测。
若没有线或补接不对，说明是哪一步；日志中的XunLuConnector供助手只读定位。
原程序内部仍可能显示CrimsonRoute/8.0.1，以安装包版本和ASI哈希认定本版。

撤销：DMM停用寻路、重新挂载并自行重启；不在运行时热卸载。
助手未自动部署，未修改游戏源文件、进程或存档，未启动或退出游戏。
来源见SOURCE-NOTICE.txt，原第三方文本见THIRD_PARTY_NOTICES.txt。
'''
    (payload/'使用说明.txt').write_text(readme,encoding='utf-8-sig')
    (payload/'SOURCE-NOTICE.txt').write_text('''XunLu 0.1.1 derives from the user-supplied CrimsonRoute 8.0.1 ASI.
Original ASI SHA256: 7f1d2e5ea6de5607b10041855feb6193d7fb78a24cfd1b86182fd1598675c2d7
Original road search, route validation, rendering, embedded data and dependencies remain the original author's work.
This version retains the 2949 adaptation and feature restrictions, adding a bounded road-start retry and separate dashed-prefix adapter.
No full original source recovery or original authorship is claimed. Author identity and whole-mod distribution license were not supplied.
Dependency notices do not establish a license for the complete original mod.
''',encoding='utf8')
    source_files=[ROOT/'original/CrimsonRoute.asi',ROOT/'original/CrimsonRoute.ini',ROOT/'src/connector.cpp',*sorted((ROOT/'tools').glob('*.py'))]
    report_files=[research/'VALIDATION.json',research/'CONNECTOR-TESTS.json',research/'live-before.json',build/'patch-manifest.json']
    record=dict(status='test; gameplay verification pending',version='0.1.1',game_build='1.0.0.2949',exe_sha256=gate['game_sha256'],asi_sha256=digest,game_hooks_unchanged=True,
        sources={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in source_files},tests={},offline_reports={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in report_files})
    save(build/'BUILD.json',record)
    save(frozen/'INPUT.json',dict(status='test candidate',name='寻路',version='0.1.1',asi_name='XunLu.asi',build_record='build/reuse-0.1.1/BUILD.json',entries={p.name:sha(p) for p in payload.iterdir() if p.is_file()}))
    print('0.1.1 payload ready for unified --test-mod 寻路')
if __name__=='__main__':main()
