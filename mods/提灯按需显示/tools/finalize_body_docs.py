from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'tools/package.py';s=p.read_text('utf8').replace('candidate-0.1.1','candidate-0.1.2').replace('提灯按需显示 0.1.1','提灯按需显示 0.1.2').replace('提灯按需显示-0.1.1','提灯按需显示-0.1.2').replace("'version':'0.1.1'","'version':'0.1.2'")
s=s.replace('0.1.0提灯功能已由用户确认通过。本版保留其外观逻辑，修复空手举手；修复效果仍待游戏验收。','0.1.1用户反馈腰侧圆环残留、右手仍举起。0.1.2补齐第三个圆环模型，并按用户建议试验全身动作统一。实际效果待游戏验收。')
s=s.replace('关灯按住Ctrl时不举右手，停下普通站立，移动保持原版自然慢走。','关灯按住Ctrl时，将右手局部叠加改为跟随原版身体动作的完整骨骼范围；站立、起步、移动、停步随游戏切换。')
s=s.replace('seven unmodified native byte contracts; production lantern reader; both gesture resource resolutions and non-player rejection','six live native API contracts; three mesh reader; body source/full mask resolver and non-player rejection; occupied hook sites verified statically and in fixtures')
s=s.replace("'10000 native gesture submit/copy/lifetime fixtures'","'10000 native gesture fixtures plus 10000 body phase/mask/owner/lifetime copies'")
p.write_text(s,encoding='utf8')
feedback={'version':'0.1.1','asi_sha256':'52772c9c6c90c210056d38b7a1981173108742b9e30f1243ba0c086162aca2ce',
 'user_feedback':['腰上残留一个圆环','右手还是举起来，开头可能几帧未举起，用户不确定'],
 'decision':'用户建议并授权全身动画统一替换实验；0.1.2跟随原版身体动画及完整骨骼范围',
 'verified_observations':['Loaded ASI hash matches 0.1.1; replaced=8, rejected=0, unresolved=0 at first diagnostic',
 'CD_Wagon_Lantern_Ring opacity=1 shares lantern entity but uses separate mesh component; other two mesh opacity=0',
 'Right-action state 5 active while upper embedded clip is neutral idle; cannot infer final bone pose from resource name alone',
 'Name pool: NoneMask_System, DefaultMask_System, NeckAndRightArm verified by full names'],
 'status':'0.1.1 not accepted; 0.1.2 gameplay pending'}
(ROOT/'research/feedback-0.1.1.json').write_text(json.dumps(feedback,ensure_ascii=False,indent=2),encoding='utf8')
(ROOT/'README.md').write_text('''# 提灯按需显示

当前交付：**0.1.2 全身动作实验版，游戏 1.0.0.2850**。0.1.1 用户反馈腰侧残留圆环、关灯 Ctrl 仍举右手；本版补齐遗漏模型，并按用户建议尝试全身动作统一。尚未游戏验收。

安装包：[提灯按需显示-0.1.2-2850-测试版-DMM.zip](dist/提灯按需显示-0.1.2-2850-测试版-DMM.zip)。

## 功能与使用

- 提灯实际举起才显示，其他时间隐藏提灯及两个独立挂环部件。包含与提灯共用实体的 CD_Wagon_Lantern_Ring。
- 只改三个模型的材质透明度；原版灯光、火焰、光效及开灯未举起时的周围照明保持。没有灯光/FX开关调用。
- 关灯 Ctrl 的实验改动：取消右手局部动作叠加，改用原版当前身体动画及 DefaultMask_System 范围；身体起步、停步、转向时同步上层，保留原版移动控制。不是固定播放单个站立动画。
- 无新增按键或配置。当前只适配克里夫的基础上半身四个右手动作分支；举灯专用动作、非玩家、未知资源及无效状态保留游戏请求。

由用户在 DMM 替换旧版、启用本 ZIP，按管理器流程挂载并重启。助手不自动部署，不改游戏源文件或手动存档。撤销：DMM 禁用并重启，不运行中热卸载。

重点复测：腰侧圆环是否消失；关灯 Ctrl 原地、起步、慢走、停步、转向；开灯 Ctrl 是否正常举灯及照明不变。随后验证读档、战斗、骑乘、F11 冥想、F12 闲置动作。上下身同步和动作自然度仍需实际画面确认。

## 验证和维护

通过：10000 次透明度恢复循环、10000 次外观入口模拟、10000 次原生提交模拟、10000 次全身跟随请求复制（时间/循环同步、只替换骨骼范围、保留上层动作归属和记录编号、引用清理），普通宿主拒绝加载。实际 C++ 只读读取器识别三模型，解析原版身体动画和完整范围，拒绝非玩家接收者。

本版并未在游戏中执行新的全身同步逻辑。旧版仍加载，三个已占用入口采用静态字节和模拟验证，六项原生API运行中字节匹配。不得将本地通过视为动作验收。

游戏 EXE SHA-256：`bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e`。不兼容版本拒绝启用，未知绑定保留原版。

复用冥想的版本校验、透明度和引用管理代码、播放器读取链；精确接入准备来自无限生存 Mod。开发依赖复用 `../冥想功能/.venv/` 的 Python/Zig 和 `research/third_party/safetyhook-0.6.9/`。不修改这些 Mod 的源码。

源码 `src/runtime.cpp`、`src/body_follow.hpp`、`src/gesture_runtime.inl`、`src/lantern_memory.hpp`；构建 `tools/build.ps1`，验证 `tools/verify.py --live`，封装 `tools/package.py`。当前构建在 `build/candidate-0.1.2/`；旧失败源码快照和证据保留，dist 仅保留当前已校验安装包。

详细证据：[研究记录](research/README.md)、[0.1.1反馈](research/feedback-0.1.1.json)。`src/action_*`、`gesture_resolver.hpp` 为旧方案维护参考，不是当前动作运行路径；不要运行旧的生成脚本覆盖新源码。
''',encoding='utf8')
p=ROOT/'research/README.md';s=p.read_text('utf8');s+='''

## 0.1.2 用户授权全身实验

0.1.1 实际反馈见 feedback-0.1.1.json；两次手势采样为 gesture-capture-20260911T194903874417Z.jsonl 和 gesture-capture-20260911T195127497478Z.jsonl。右手动作状态5仍在，但上层叶子中的动画已是普通站立，原生拒绝/解析失败计数均0；这只能确认请求替换，不能确认最终骨骼姿势。用户随后提出“将全身动画统一换掉试试”。

圆环是 CD_Wagon_Lantern_Ring，与 CD_Lantern 共用实体却使用第二个独立渲染组件。旧代码只覆盖前两个模型，遗漏此组件。本版增加第三槽；唯一性检查改为组件不能重复、允许实体共用。复用原透明度租约，灯光/FX逻辑不变。

新动作方案读取玩家 channel1 已有身体动画，将右手请求改用同一绑定和播放进度，骨骼范围由 NeckAndRightArm 改为 DefaultMask_System。原生选择站立/起步/慢走/停步的逻辑继续运行。channel1 新请求先执行原函数一次，再用当前channel0记录编号同步上层；不重复提交下层请求，不在渲染帧里强制播放。同步前后核对当前玩家、基础上半身节点4..7和记录编号，状态已变则跳过。上层进入阶段只接受两条精确右手资源键和完整路径验证；非玩家、举灯专用命名空间、未知动作、附加引用不明时均保留原请求。

2DAE196..2DAE1BB 静态核对：原函数仅对 FFFFFFFF 记录编号分配新编号，否则保留已有编号；2DAE679返回最终编号。同步时保留原上层编号和source group/id，检查返回一致；异常累计拒绝计数，仍须游戏内验证生命周期。当前播放器叶子5A49EF0，委托节点5A49DE0/+98，当前记录+50，player+1C8为通道表。来源为既有冥想只读链并经本次实际快照核对。

mask-names-0.1.2.json 核对实际范围名称：1570=NoneMask_System、1571=DefaultMask_System、B9C7=NeckAndRightArm。普通共用待机下层使用None，上层使用Default；读取器仅在完整名称核对成功时选Default，不对未知编号盲写。body_reader只读实测成功，非玩家被拒绝。

0.1.2 尚未游戏验收，尤其完整范围在混合后的效果、站走同步和已有记录编号更新要靠用户测试确认。构建与校验见 ../build/candidate-0.1.2/。旧版原始交付记录保留在各自build；本README上方版本段落为历史，不代表当前实现。
''';p.write_text(s,encoding='utf8')
