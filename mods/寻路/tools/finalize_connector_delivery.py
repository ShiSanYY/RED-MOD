"""Verify unified package, then retire only this mod's older generated ZIPs."""
from prepare_delivery import ROOT,sha,save
import json,zipfile
def main():
    receipt=json.loads((ROOT/'research/pinyin-release/TEST-DELIVERY.json').read_text('utf8'))
    package=(ROOT/receipt['package']).resolve();assert package.is_relative_to(ROOT.resolve())
    assert package.name=='寻路-0.1.1-2949-DMM.zip' and sha(package)==receipt['sha256']
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None
        import hashlib
        assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==receipt['entries']
        assert [n for n in z.namelist() if n.endswith('.ini')]==['XunLu.ini']
    check=package.with_suffix('.zip.sha256')
    assert check.read_text('utf8').split()[0]==sha(package)
    manifest=json.loads((ROOT/'build/reuse-0.1.1/patch-manifest.json').read_text())
    assert manifest['sha256']==receipt['entries']['XunLu.asi']
    reports=[json.loads((ROOT/'research/dashed-connector'/name).read_text('utf8')) for name in ('VALIDATION.json','CONNECTOR-TESTS.json')]
    assert all(r['offline_passed'] and r['asi_sha256']==manifest['sha256'] for r in reports)
    deleted=[]
    for p in ROOT.rglob('寻路-*.zip*'):
        path=p.resolve()
        assert path.is_relative_to(ROOT.resolve())
        if path in (package,check) or not p.is_file():continue
        if not (p.name.endswith('.zip') or p.name.endswith('.zip.sha256')):continue
        deleted.append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p)))
        p.unlink()
    save(ROOT/'research/dashed-connector/DELIVERY.json',dict(receipt,old_packages_deleted_after_verification=deleted,
        offline_checks=sum(len(r['checks']) for r in reports),actual_load=False,gameplay_accepted=False,game_files_written=False))
    text=f'''# 寻路（XunLu）

当前交付：**0.1.1 / 游戏1.0.0.2949，测试包，等待本版游戏内验收**。

用户最终范围：当前位置无法正常接入路线，或原路线检查拒绝时，尝试最近的可用道路起点。仅“当前位置→道路起点”显示细直虚线；道路起点→终点继续正常显示。保留原道路算法及道路内部通行检查，不在道路中间补虚线。只有大小地图指引；快捷键、手动绘线、世界3D线、自动移动和镜头控制继续禁用。

安装包：[寻路-0.1.1-2949-DMM.zip](build/test-delivery/寻路-0.1.1-2949-DMM.zip)，同目录有UTF-8 SHA256侧车校验。

## 安装与本轮验收

1. 在DMM停用旧寻路，导入上面的新ZIP并启用、挂载，然后由用户自行重启游戏。不要同时启用原CrimsonRoute或其他同类寻路Mod；XunLu.asi和XunLu.ini成对更新。
2. 站在离路位置，用原生地图设置道路附近的目标。查看大地图：人物到道路起点应为细虚线，之后为正常道路路线；缩放和拖动应保持对齐。
3. 关闭地图检查小地图；走动和转向，观察补接是否跟随人物。回到道路检查正常路线，再换目标、取消目标，检查旧线清除。
4. 同时观察其他常用Mod功能。发生异常时反馈对应步骤即可，日志中的XunLuConnector记录候选起点和失败原因，供助手只读核查。

虚线仅为方向提示，不代表该直线可通行。当前加载的道路图内，按三维距离选最多32个最近候选，逐一交由原寻路和原道路边检查验证；仍无有效道路段时不画虚构路线，不保证所有位置都出线。目标末段继续沿用原Mod逻辑。

撤销：DMM停用寻路、重新挂载并自行重启。不在游戏运行时热卸载。助手未部署游戏目录，未写游戏进程、源文件或存档，未启动或退出游戏。

## 验证状态

- 本版{sum(len(r['checks']) for r in reports)}项离线检查通过：原机码寻路、有效道路起点重试、三类道路资格、断开道路跳过、内部异常陡边拒绝、取消请求、正常路线保持、大小地图独立虚线参数、原生地图投影、失效位置/目标清除、PE结构与原适配门禁。
- 模拟器执行原始寻路和投影代码；内存/CRT/日志使用离线替身，最终GPU绘制被捕获而未显示。因此不宣称游戏画面验收通过。
- PID7580只读核对11个现用ASI，与当前包哈希一致；两个8字节地图槽归属旧版XunLu，与已记录其他Mod覆盖区间不重叠。本版沿用完全相同的游戏钩子。
- 新版Windows实际加载、完整工作线程发布结果、GPU画面以及游戏内组合待用户本轮验收。原0.1.0已经实际加载且用户确认站在明确道路上能出路线；此结论不转移给0.1.1的新功能。
- ZIP CRC、逐文件SHA、INI/ASI同名、侧车校验通过后，才删除旧寻路安装包及校验文件。旧源码、ASI/INI基准和诊断保留在build/reuse-0.1.0与research。

## 实现与维护

原件为用户提供的CrimsonRoute 8.0.1原生ASI，不是恢复出的完整源码。原道路搜索、校验和绘制仍来自原作者。新增源码仅负责道路起点重试及分段绘制适配，见[src/connector.cpp](src/connector.cpp)。作者身份/整Mod分发许可未随输入提供，保留原件和第三方声明，不冒称原实现为本项目原创。

0.1.1在原ASI追加独立代码、数据及合并的异常展开表；代码页不可写，没有新增导入、TLS或游戏钩子。只改ASI内三处寻路调用和两处主路线绘制调用；候选搜索保持原阻断和道路资格，最终道路段仍经过原130f50检查。绘制暂存并恢复原渲染线程的点列，补接使用原Dashed枚举2、1.25像素、6/4虚线长度/间隔，无描边；正常道路参数原样传递。

游戏槽保持：大地图566ff90→da8ff0、小地图5674520→e13d80，各8字节；未知占用继续拒绝。现有Mod初始化状态已只读保存；未知第三方叠加层及不同加载顺序的画面组合未覆盖。

游戏EXE SHA256：`a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a`。

本版ASI SHA256：`{manifest['sha256']}`。

本版ZIP SHA256：`{receipt['sha256']}`。

证据：[新增回归](research/dashed-connector/CONNECTOR-TESTS.json)、[适配门禁](research/dashed-connector/VALIDATION.json)、[现用Mod](research/dashed-connector/live-before.json)、[交付与清理](research/dashed-connector/DELIVERY.json)、[补丁清单](build/reuse-0.1.1/patch-manifest.json)。首次删减和无路线调查保存在research/compat-2949与research/no-lines-0.1.0；旧交付文档在build/reuse-0.1.0/release-input。

复现顺序（在E:\\RED MOD）：

```powershell
python "mods/寻路/tools/build_connector.py"
python "mods/寻路/tools/test_connector.py"
python "mods/寻路/tools/validate_xunlu.py" --connector
python "mods/寻路/tools/audit_live.py" --connector
python "mods/寻路/tools/prepare_connector_delivery.py"
python "tools/maintenance/repackage_pinyin.py" --test-mod 寻路
python "mods/寻路/tools/finalize_connector_delivery.py"
```

依赖：Python pefile；Capstone复用mods/存档装备齿轮添加/build/python-deps；Unicorn安装在本Mod build/python-deps；Zig复用mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe，编译缓存仅在寻路/build。只有audit_live需只读游戏进程权限，其余不访问真实游戏进程。调试日志内部可能仍显示CrimsonRoute/8.0.1，以哈希认定版本。
'''
    (ROOT/'README.md').write_text(text,encoding='utf8')
    print(json.dumps(dict(package=str(package),sha256=receipt['sha256'],deleted=deleted),ensure_ascii=True))
if __name__=='__main__':main()
