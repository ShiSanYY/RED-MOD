"""Bind explicit user acceptance to the unchanged 0.1.1 test payload."""
from pathlib import Path
import hashlib, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/release-0.1.1'
receipt = json.loads((ROOT/'research/pinyin-release/TEST-DELIVERY.json').read_text('utf8'))
package = ROOT/receipt['package']
assert hashlib.sha256(package.read_bytes()).hexdigest() == receipt['sha256']
with zipfile.ZipFile(package) as z:
    assert z.testzip() is None
    assert {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()} == receipt['entries']
record = {
    'status': 'user accepted', 'version': '0.1.1',
    'tested_package_sha256': receipt['sha256'],
    'tested_asi_sha256': receipt['entries']['XunLu.asi'],
    'tested_ini_sha256': receipt['entries']['XunLu.ini'],
    'user_confirmation': '当前运行确认没有问题了   可以封装了',
    'scope': '用户确认当前运行正常；仅当前位置到有效道路起点细直虚线，其后道路路线正常显示，限大小地图。',
    'assistant_visual_verification': False,
    'assistant_live_module_hash_verification_this_review': False,
    'runtime_log_evidence': 'LOG-REVIEW.json',
    'offline_checks': {'count':107,'reports':['../dashed-connector/CONNECTOR-TESTS.json','../dashed-connector/VALIDATION.json']},
    'known_observation': 'PID8968日志在同一三位小数位置约19分钟内有1740次route_deviation重算；尚未测量CPU/帧率影响。用户获告知该现象后仍确认封装，保持已验收二进制，不宣称已修复。',
    'not_verified': ['助手现场GPU画面','本轮实际加载模块逐一SHA256及组合状态','所有地区及特殊路线','其他加载顺序'],
    'game_files_written': False,
}
(OUT/'ACCEPTANCE.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf8')
(OUT/'使用说明.txt').write_text('''寻路（XunLu）0.1.1 正式版 / 游戏构建 2949

功能：仅大地图、小地图路线指引。当前位置不能正常接入道路时，以细直虚线连接到最近的有效道路路线起点，之后正常显示道路路线。
不包含原Mod快捷键、手动绘线、世界3D导航线、自动移动或镜头控制。

安装：在DMM停用旧寻路或原CrimsonRoute，导入本ZIP，启用并挂载，由用户自行重新启动游戏。不要同时启用原CrimsonRoute或其他同类寻路Mod。
XunLu.asi与XunLu.ini成对安装。已安装0.1.1测试包的用户无需重新安装，本正式包仅更新说明，ASI与INI完全相同。
撤销：在DMM停用寻路，重新挂载并自行重启游戏；不要运行时热卸载。

限制：虚线只指方向，不保证直线可通行。仅在已加载道路图内尝试最多32个最近候选；无有效道路段时不会画虚构路线。道路中间不补虚线，目标末段保留原Mod逻辑。
验证：107项离线检查通过；运行日志确认补接及道路路线成功发布；用户确认当前运行正常并授权正式封装。助手未独立取得本轮游戏截图，未复核本轮全部模块哈希及组合效果，不承诺所有场景。
维护记录：离路且与道路存在高度差时，日志观察到站定反复重算。尚未测量帧率影响，本版保留用户验收内容，未宣称修复。

原道路算法和绘制复用用户提供的CrimsonRoute 8.0.1原生ASI，完整源码未恢复。来源及第三方声明见同包SOURCE-NOTICE.txt和THIRD_PARTY_NOTICES.txt；不冒称原实现为本项目原创。
开发及封装未向游戏目录部署、未修改游戏源文件、进程或存档，未启动或退出游戏。
''', encoding='utf8')
print('Acceptance and formal instructions prepared; runtime payload unchanged.')
