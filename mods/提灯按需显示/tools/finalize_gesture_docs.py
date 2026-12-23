from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'tools/package.py'
s=p.read_text('utf8').replace('0.1.0','0.1.1').replace("['policy','frame','load']","['policy','frame','load','gesture']")
s=s.replace("('observer_host.hpp','冥想功能/src/game-2850/observer_host.hpp'),","('native_clip_trial.hpp','冥想功能/src/game-2850/native_clip_trial.hpp'),\n                     ('observer_host.hpp','冥想功能/src/game-2850/observer_host.hpp'),")
s=s.replace('本地及只读检查通过，尚未加载进游戏验收。','0.1.0提灯功能已由用户确认通过。本版保留其外观逻辑，修复空手举手；修复效果仍待游戏验收。')
s=s.replace('三个','七个').replace("'action reference scope/rollback'","'10000 native gesture submit/copy/lifetime fixtures'")
s=s.replace('three native byte contracts and production lantern reader','seven unmodified native byte contracts; production lantern reader; both gesture resource resolutions and non-player rejection')
s=s.replace("'firearm action config identification'","'meditation native owned request and clip resolver; failed config edit retained only as research'")
p.write_text(s,encoding='utf8')
p=ROOT/'README.md';s=p.read_text('utf8')
a=s.index('当前：');b=s.index('## 功能',a)
s=s[:a]+'''当前：**0.1.1 动作修复测试版，适配 1.0.0.2850**。用户已确认 0.1.0 提灯功能正常，但关灯 Ctrl 仍举右手。本版保留提灯外观代码，改为替换实际提交的两段右手动画；修复效果待用户游戏内验证。

安装包：[提灯按需显示-0.1.1-2850-测试版-DMM.zip](dist/提灯按需显示-0.1.1-2850-测试版-DMM.zip)。在 DMM 替换旧版并重启游戏后生效。

''' +s[b:]
s=s.replace('候选只在独立宿主做过拒绝加载检查。','0.1.1 完成独立宿主、动画调用模拟和实际资源只读检查；仍未在游戏内执行新动作替换。')
a=s.index('已完成：');b=s.index('\n\n限制：',a)
s=s[:a]+'''已完成：10000 次透明度恢复循环、10000 次外观接入模拟、10000 次动画提交模拟（原调用恰好一次、参数/循环/遮罩保留、引用成对清理）、普通宿主拒绝加载。九项静态接口、七项未占用运行接口匹配；实际 C++ 读取器核对提灯及两段右手动画可解析到普通站立，非玩家对象被拒绝。旧版仍运行的两个外观接入点未重复进行原字节比较，沿用已验收源码并验证静态字节及模拟兼容。
''' +s[b:]
s=s.replace('动作替换仅修改克里夫基础上半身动作表','动作替换仅针对当前克里夫玩家、基础上半身命名空间中的两段右手动画请求')
s=s.replace('的装备对象识别、弱引用校验、原版透明度接口和版本校验','的装备对象识别、弱引用校验、原版透明度接口、版本校验、动画请求引用管理和资源查找')
p.write_text(s,encoding='utf8')
p=ROOT/'research/README.md';s=p.read_text('utf8')
s=s.replace('空手动作只把 basic_upper','0.1.0 已失败的尝试：空手动作只把 basic_upper')
a=s.index('## 状态')
s=s[:a]+'''## 0.1.1 动作修复

用户确认 0.1.0 提灯功能正常，空手仍举右手。第二次复现采样 `timeline-20260911T192722949252Z.jsonl` 中，约146秒 basic_upper 索引5运行配置已为[0,0]，右手仍举起：只改配置不能替换已有缓存绑定。原失败源码保留在 `../build/candidate-0.1.0/src-snapshot/`；当前 src/action_* 也仅保留为未编译的诊断参考，runtime 已移除所有配置写入。

新入口 2DADED0 是原生包装器 2CC8FC0 调用的实际动画播放器入口，后三参数由静态反汇编核对为播放器、0x98请求、布尔标记，返回32位记录结果。选择内层入口避免覆盖冥想占用的外层入口。入口7字节在独立真实机器码夹具中验证。见 `clip-submit-0.1.1.txt`。

只匹配当前玩家的 basic_upper 命名空间及完整资源路径：右手 ready键E2C8D93A、aim键6BF0F3E4。从玩家当前资源集合新鲜查找普通站立键687AAA19（8秒），不持久缓存地址。复用冥想 OwnedRequestCopy 的原生引用复制和清理；仅替换资源绑定和时间范围，保留循环、骨骼遮罩、移动参数、记录编号及两项附加引用。原函数只调用一次，失败返回值原样传回。左手举灯路径不匹配；未知对象/资源读取失败保留原请求。通过导出计数器可诊断匹配、解析失败、原生拒绝。

`gesture-resources-0.1.1.json` 为当前玩家已加载的资源只读证据。实际 C++ resolver 对两段右手源均找到普通站立，读量2563/2567字节；伪造非玩家接收者均被拒绝。九项静态代码保护、七项运行中未占用接口均匹配。旧0.1.0仍运行的外观双入口不在本次运行原字节比较范围，保留原版已验收函数及独立测试。

## 状态

当前打包与校验见 `../build/candidate-0.1.1/verification-live.json`、`delivery.json`。提灯功能的用户确认见 `feedback-0.1.0.json`。0.1.1 动作修复仅本地模拟及只读检查通过，实际请求是否经过此入口以及上半身混合后的站立/慢走效果仍待游戏验证，不能把成功构建当成游戏验收。未自动部署、未修改游戏文件、未关闭游戏。
'''
p.write_text(s,encoding='utf8')
