"""Freeze validated local payload for the project's unified test-package entry."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def main():
    build=ROOT/'build/reuse-0.1.0';validation=ROOT/'research/compat-2949/VALIDATION.json'
    gate=json.loads(validation.read_text(encoding='utf8'));assert gate['offline_passed'] and all(x['passed'] for x in gate['checks'])
    assert sha(build/'XunLu.asi')==gate['asi_sha256'] and sha(build/'XunLu.ini')==gate['ini_sha256']
    frozen=ROOT/'build/pinyin-release';payload=frozen/'payload';payload.mkdir(parents=True,exist_ok=True)
    for name in ['XunLu.asi','XunLu.ini']:shutil.copyfile(build/name,payload/name)
    readme='''寻路（XunLu）0.1.0 — 游戏2949测试包

复用用户提供的CrimsonRoute 8.0.1机器码，保留原道路寻路和大小地图路线绘制。
无需快捷键：在游戏原生地图设置目标或追踪任务后，由原逻辑自动算路。
本版禁用Mod快捷键、手动绘制路线、世界3D导航线及自动移动/镜头控制。
原二进制的算法和依赖未重写，内部日志/导出仍可能显示CrimsonRoute和8.0.1。

本包完成离线检查，尚未经过Windows实际加载和游戏画面验收。
只适配核对过的CrimsonDesert.exe 1.0.0.2949。

安装：
1. 在DMM停用原CrimsonRoute或其他同类寻路Mod；保留你平时启用的其他Mod。
2. 在DMM导入本ZIP并启用“寻路”，正常挂载。请由你自行重新启动游戏。
3. 进入可活动场景，在大地图用游戏自带操作设置一个道路附近的目标。

一次测试顺序：
1. 确认大地图有路线，缩放/拖动仍对齐；关闭地图查看小地图路线。
2. 走动、转向，检查小地图路线位置；换一个目标，确认路线更新。
3. 取消目标并检查路线清除；追踪一个任务，再观察大小地图。
4. 确认世界场景没有3D线，角色不会自己走路或转镜头，原Mod快捷键没有反应。
5. 确认其他已启用Mod的常用功能正常。

如路线未出现或报错，告诉助手出现在哪一步；无需自行查地址或修改配置。
保留自动生成的CrimsonRoute日志，助手可按本ASI哈希继续核查。

配置：XunLu.ini必须与XunLu.asi同名主体、放在一起。保留的旧字段供原逻辑读取，
已停用功能无需配置或设快捷键。缺少INI时，二进制自带同样的禁用默认值。

撤销：DMM停用寻路，重新挂载并自行重启游戏；不在运行中热卸载ASI。
本次助手未自动安装，未写游戏源文件、游戏进程或存档，未启动/退出游戏。
来源及第三方文本见SOURCE-NOTICE.txt和THIRD_PARTY_NOTICES.txt。
'''
    (payload/'使用说明.txt').write_text(readme,encoding='utf-8-sig')
    notice='''XunLu 0.1.0 is a local derivative of the user-supplied CrimsonRoute 8.0.1 ASI.
Original SHA256: 7f1d2e5ea6de5607b10041855feb6193d7fb78a24cfd1b86182fd1598675c2d7
Original route computation, rendering, embedded data and dependencies remain the original author's work.
This project only disables unwanted entry points/configuration and adapts verified 2949 map/UI guards.
No recovered full source code or authorship claim is made. Original author identity and whole-mod
distribution license were not included in the supplied files. Extracted dependency notices are retained;
those notices do not establish a license for the complete original mod.
'''
    (payload/'SOURCE-NOTICE.txt').write_text(notice,encoding='utf8')
    texts=[]
    for p in sorted((ROOT/'research/original-8.0.1/embedded').glob('*.licenses.txt')):
        texts.append(('Original embedded text: '+p.name+'\n').encode()+p.read_bytes())
    (payload/'THIRD_PARTY_NOTICES.txt').write_bytes(b'\n\n'.join(texts))
    sources={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in [ROOT/'original/CrimsonRoute.asi',ROOT/'original/CrimsonRoute.ini',*sorted((ROOT/'tools').glob('*.py'))]}
    reports={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in [validation,ROOT/'research/compat-2949/live-before.json',build/'patch-manifest.json']}
    record=dict(status='test; gameplay verification pending',version='0.1.0',game_build='1.0.0.2949',exe_sha256=gate['game_sha256'],asi_sha256=gate['asi_sha256'],sources=sources,tests={},offline_reports=reports)
    save(build/'BUILD.json',record)
    entries={p.name:sha(p) for p in payload.iterdir() if p.is_file()}
    save(frozen/'INPUT.json',dict(status='test candidate',name='寻路',version='0.1.0',asi_name='XunLu.asi',build_record='build/reuse-0.1.0/BUILD.json',entries=entries))
    print('Frozen payload; invoke tools/maintenance/repackage_pinyin.py --test-mod 寻路')
if __name__=='__main__':main()
