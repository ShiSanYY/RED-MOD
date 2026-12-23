"""Record the user-accepted 2976 releases in project documentation."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
REPORT = json.loads((ROOT / "research/update-2976/FORMAL-PROMOTION.json").read_text("utf-8"))
MOD_DIRS = {
    "滑翔弓模型修复": "滑翔弓模型闪现修复",
    "火枪免装弹": "火枪免装弹",
    "冥想": "冥想功能",
    "取消收武器警戒": "取消收武器警惕状态",
    "提灯按需隐藏": "提灯按需显示",
    "无限生存": "无限生存与风雨项链零冷却",
    "猫猫": "猫猫",
    "全技能满级与派遣解限": "技能升级解限和派遣任务要求解除",
    "马上武器安放": "马上武器安放",
    "比吉奥内模型替换": "比吉奥内模型替换",
}

for item in REPORT["packages"]:
    name, version = item["name"], item["version"]
    path = ROOT / "mods" / MOD_DIRS[name] / "README.md"
    source = path.read_text("utf-8")
    begin, end = "<!-- UPDATE-2976-TEST -->", "<!-- /UPDATE-2976-TEST -->"
    assert source.count(begin) == source.count(end) == 1, path
    before, rest = source.split(begin, 1)
    old, after = rest.split(end, 1)
    assert not before.strip(), path
    formal = (
        f"<!-- UPDATE-2976-FORMAL -->\n"
        f"## 当前正式版：{version}，游戏 1.0.0.2976\n\n"
        f"2026-09-24 用户确认本轮测试没有问题，{name} {version} 已转为正式版。"
        "ASI、INI、游戏资源与已测试包逐字节相同，仅包装说明更新；验收限于用户实际测试的场景。"
        f"[正式 ZIP](../../{item['formal_zip']}) 与同名 `.zip.sha256` 均在项目根目录 `安装包/`。"
        "已在 DMM 安装对应测试版且运行正常时，无需重新安装；新装时仅启用一份同功能包。"
        "[转正校验记录](../../research/update-2976/FORMAL-PROMOTION.json)。\n"
        "<!-- /UPDATE-2976-FORMAL -->\n\n"
    )
    if name == "提灯按需隐藏":
        old = old.replace("## 2976 当前测试包", "## 1.0.10 修补与验收细节（历史记录）", 1)
        old = old.replace("提灯按需隐藏-1.0.10-2976-测试-DMM.zip", "提灯按需隐藏-1.0.10-2976-DMM.zip")
        old = old.replace("1.0.10 测试 ZIP", "1.0.10 正式 ZIP")
        old = old.replace("安装：自行退出游戏，在DMM停用1.0.9，导入1.0.10，仅启用一份同功能包；", "新装：自行退出游戏，在DMM导入当前正式包，仅启用一份同功能包；")
        section = begin + old + end + after
    else:
        section = after
    path.write_text(formal + section, "utf-8")

path = ROOT / "mods/寻路/README.md"
old = path.read_text("utf-8")
assert not old.startswith("## 当前状态：已停止开发")
path.write_text(
    "## 当前状态：已停止开发（2026-09-24）\n\n"
    "用户明确不再继续寻路 Mod。0.2.2 测试 ZIP 与 SHA 已从 `E:\\RED MOD\\安装包` 清理，"
    "没有 2976 正式交付包；旧源码、原件副本与失败诊断仅留作历史资料，不再开发、适配或封装。"
    "此前已在 DMM 安装的寻路包不会因此自动停用，用户可在 DMM 自行停用并重新挂载。"
    "下文是历史开发记录，其中的测试包链接已失效。\n\n" + old,
    "utf-8",
)

print("updated 10 release READMEs and XunLu status")
