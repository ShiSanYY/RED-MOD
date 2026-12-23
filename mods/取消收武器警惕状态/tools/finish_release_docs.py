"""Record the user's successful v5 acceptance and the completed release."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
history=ROOT/'research/README_BEFORE_RELEASE.md'
if history.exists():raise RuntimeError('Release docs already finalized')
history.write_text('# 发布前的历史 README 快照\n\n以下内容是更新正式版状态之前的记录，不代表当前状态。当前入口请看项目 README.md。\n\n'+(ROOT/'README.md').read_text(encoding='utf-8'),encoding='utf-8')
(ROOT/'README.md').write_text('''# 取消收武器警惕状态

**1.0.0 已生成 DMM 安装包。2026-09-09 用户确认第五版“成功了”，正式版沿用同一动作核心并取消5分钟测试限制。**

武器收起时，警戒、进战以及战斗中再次收武器都使用普通待机和移动，覆盖整个人物的上下身动作选择；拔出武器沿用原版。走路、跑步、冲刺、方向和动作衔接继续由游戏根据输入选择，不改变敌人发现或攻击玩家的逻辑。

## 使用

1. 由你退出当前游戏，清除本次测试留下的临时模块。
2. 在 DMM（Definitive Mod Manager）导入 [CrimsonSheathedMovement-1.0.0-DMM.zip](dist/CrimsonSheathedMovement-1.0.0-DMM.zip)，启用并执行 Mount。
3. 重新启动游戏、读档即可持续生效，无需测试控制程序或额外按键。

撤销时退出游戏，在 DMM 禁用/卸载、重新 Mount，再启动。详细步骤见[安装与撤销说明](docs/安装与撤销说明.md)。不要同时加载旧试验版。

## 版本与验证

- 适配的游戏 EXE 文件版本：1.0.0.2760。
- EXE SHA-256：`4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454`。
- 用户已验收第五版的游戏内效果；正式版动作回调、桥接与11组条件证据和它完全一致。
- 正式版通过3000次桥接测试、11组范围保护与永久启用测试，以及两个独立非游戏宿主的拒绝检查；安装包结构及文件内容校验通过。
- 本轮未向游戏源目录安装，DMM 导入后的实际自动加载仍待用户首次安装验证。长期游玩、其他角色和所有特殊动作组合未逐项验证。
- 已验证动作表为 Kliff（1_phm）。游戏更新后EXE哈希不匹配则自动不启用，需重新适配。

助手本轮没有退出游戏、部署文件到游戏目录或修改游戏资源/手动存档。所有研发和交付文件留在本目录。

## 源码与维护

- [正式源码](src/release/sheathed_alert.cpp)：启动、版本保护、上下身资格条件修改。
- [实现方式](docs/实现方式.md)：为什么前四版失败、最终11组条件、指针链和桥接要求。
- [更新适配手册](docs/更新适配手册.md)：构建、验证、打包、游戏更新后的重新取证流程。
- [构建脚本](tools/build_release.ps1)、[验证脚本](tools/validate_release.py)、[打包脚本](tools/package_release.py)、[备份脚本](tools/backup_baseline.py)。
- `vendor/safetyhook-0.6.9/` 保留全部编译依赖源码和许可证；成品不依赖其他 Mod。
- `backups/LATEST.json` 指向带逐文件 SHA-256 的完整维护备份。源码、相关研究资源副本、运行记录和依赖工具均保留；维护 ZIP 不应导入 DMM。
- [动作清单](research/MOVEMENT_INVENTORY.md)与[成功阶段记录](research/PROGRESS_11.md)。旧版状态保留在[历史 README](research/README_BEFORE_RELEASE.md)及各阶段文件中。

正式版 ASI SHA-256：`ee7c3505c05744d72cf038be5be2b1132b39f0358f6934a07dafd0c5f5b23f9f`。

DMM ZIP SHA-256：`00ea09d5100b56c24a107282d0b4af2cbad2770d20688464d42c52d1858b1c59`。
''',encoding='utf-8')
with (ROOT/'research/PROGRESS_11.md').open('a',encoding='utf-8') as f:
    f.write('''

## 最新结论：用户验收成功，转正式交付

2026-09-09，用户明确回复：“成功了 可以保存为DMM可以安装的格式了，同时保留实现方式和源码，以便于后续游戏更新时我们更新mod”。因此上文“等待验收”已结束，第五版作为用户验收成功基线。

正式版1.0.0位于src/release，回调/桥接/条件证据与v5一致，生命周期改为自动持续启用，没有300秒限制、硬编码项目路径、INI或测试日志。新ASI SHA-256 ee7c3505c05744d72cf038be5be2b1132b39f0358f6934a07dafd0c5f5b23f9f；成功v5 DLL保持原文件不变。

正式版测试通过：3000次原生桥接，11组条件保护，默认永久启用，非游戏宿主拒绝（包含同名CrimsonDesert.exe的独立测试程序），无测试目录运行文件生成。验证详见build/release-1.0.0/VALIDATION.json。DMM ZIP仅含一个根目录ASI，内容和哈希核验通过。

源码、依赖、构建及打包脚本、实现方式、更新适配手册、研究和验收记录都保留，维护备份索引为backups/LATEST.json。游戏源目录仍未部署，当前游戏由用户保留运行；正式安装后自动加载与长期使用不能由本次离线测试代替。
''')
(ROOT/'research/ACCEPTANCE_1.0.0.json').write_text(json.dumps({
    'date_local':'2026-09-09','user_confirmation':'成功了 可以保存为DMM可以安装的格式了，同时保留实现方式和源码，以便于后续游戏更新时我们更新mod',
    'accepted_trial':'v5','accepted_trial_sha256':'38f92e47499d4c324125f0fb25acaeebc572d454be71d396d64acbe8d9b29e1d',
    'capture':'research/runtime_observations/20260908T172509386692Z_timed_enemy_v5.jsonl',
    'release':'1.0.0','release_asi_sha256':'ee7c3505c05744d72cf038be5be2b1132b39f0358f6934a07dafd0c5f5b23f9f',
    'core_identical':True,'dmm_install_verified':False
},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('README, acceptance and successful baseline recorded.')
