"""Check formal/test byte identity, then update project-local release records."""
from pathlib import Path
import hashlib, json, zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/release-0.1.1'
release=json.loads((OUT/'DELIVERY.json').read_text('utf8'))
trial=json.loads((ROOT/'research/pinyin-release/TEST-DELIVERY.json').read_text('utf8'))
package=ROOT/release['package']
assert hashlib.sha256(package.read_bytes()).hexdigest()==release['sha256']
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==release['sha256']
with zipfile.ZipFile(package) as formal, zipfile.ZipFile(ROOT/trial['package']) as test:
    assert formal.testzip() is None and test.testzip() is None
    assert set(formal.namelist())==set(test.namelist())
    changed=[n for n in formal.namelist() if formal.read(n)!=test.read(n)]
    assert changed==['使用说明.txt']
    assert all(hashlib.sha256(formal.read(n)).hexdigest()==digest for n,digest in release['entries'].items())
    assert all(n=='XunLu.ini' for n in formal.namelist() if n.endswith('.ini'))
(OUT/'FINAL-INTEGRITY.json').write_text(json.dumps({'status':'passed','package_sha256':release['sha256'],'changed_from_accepted_test':changed,'all_other_entries_byte_identical':True,'crc_verified':True,'sidecar_verified':True},ensure_ascii=False,indent=2),encoding='utf8')
p=ROOT/'README.md';text=p.read_text('utf8')
text=text.replace('当前交付：**0.1.1 / 游戏1.0.0.2949，测试包，等待本版游戏内验收**。','当前交付：**0.1.1 / 游戏1.0.0.2949，正式版，用户确认当前运行正常并授权封装**。\n\n正式包只更新使用说明；ASI、INI及来源声明与用户验收的0.1.1测试包逐字节相同，已安装该测试包无需重装。')
text=text.replace('(build/test-delivery/寻路-0.1.1-2949-DMM.zip)','(dist/寻路-0.1.1-2949-DMM.zip)')
text=text.replace('## 安装与本轮验收','## 安装与检查方法')
text=text.replace('因此不宣称游戏画面验收通过。','离线结果本身不代表游戏画面。用户现已确认当前运行正常；助手本轮未取得截图，不能称独立视觉检查通过。')
text=text.replace('- 新版Windows实际加载、完整工作线程发布结果、GPU画面以及游戏内组合待用户本轮验收。原0.1.0已经实际加载且用户确认站在明确道路上能出路线；此结论不转移给0.1.1的新功能。','- 本轮PID8968日志确认大小地图槽初始化、1712次虚线补接成功与1748次道路路线成功发布。用户明确“当前运行确认没有问题了，可以封装了”，验收仅限其本轮测试范围。检查时游戏已关闭，助手未取得画面或本轮内存/模块哈希，组合状态及其他加载顺序未补验。\n- 已记录维护问题：同一三位小数位置约19分钟内1740次偏离路线重算。原机码含道路高度差达到4米时强制触发重算的分支，与本次现象吻合；尚未完成现场归因、CPU/帧率测量或修复。用户获告知后仍明确授权原样封装，不将此问题写为已解决。')
text=text.replace('本版ZIP SHA256：`'+trial['sha256']+'`。','本版正式ZIP SHA256：`'+release['sha256']+'`。\n\n正式验收及完整性证据：[用户验收](research/release-0.1.1/ACCEPTANCE.json)、[运行日志核查](research/release-0.1.1/LOG-REVIEW.json)、[正式交付](research/release-0.1.1/DELIVERY.json)、[逐字节校验](research/release-0.1.1/FINAL-INTEGRITY.json)。历史测试包SHA与旧证据保留，不回写历史报告。')
text=text.replace('复现顺序（在E:\\RED MOD）：','开发测试构建顺序（历史流程，不用于覆盖正式版验收；任何二进制修改都须重新验收）：')
p.write_text(text,encoding='utf8')
root=ROOT.parents[1]/'AGENTS.md';text=root.read_text('utf8')
entry='- 2026-09-22 寻路（XunLu）0.1.1正式封装：用户明确“当前运行确认没有问题了，可以封装了”。统一promote入口仅改说明，ASI/INI与测试包逐字节相同，ASI SHA '+trial['entries']['XunLu.asi']+'，正式ZIP SHA '+release['sha256']+'。CRC/逐项SHA/同名/侧车通过。PID8968日志1712次补接、1748次道路发布成功；本轮检查时游戏已关闭，助手未取得截图/现场模块哈希，不能声明独立画面及组合验收。站定约19分钟1740次重算已告知并记录，未测性能影响、未修复；用户随后授权原样封装。正式dist包可交付，测试安装包完整性校验后清理，源码证据保留；未部署/写游戏进程源文件存档/启停游戏。见mods/寻路/research/release-0.1.1。\n\n'
if entry not in text:
    text=text.replace('## 长期记录\n','## 长期记录\n\n'+entry,1)
root.write_text(text,encoding='utf8')
print('Formal package integrity and exact runtime byte identity passed; documentation updated.')
