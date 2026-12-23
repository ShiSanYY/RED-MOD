from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'tools/package.py';s=p.read_text('utf8')
s=s.replace('candidate-0.1.2','candidate-0.1.3').replace('提灯按需显示 0.1.2','提灯按需显示 0.1.3').replace('提灯按需显示-0.1.2','提灯按需显示-0.1.3').replace("'version':'0.1.2'","'version':'0.1.3'")
s=s.replace("['policy','frame','load','gesture']","['policy','frame','load','gesture','binding']")
s=s.replace('0.1.1用户反馈腰侧圆环残留、右手仍举起。0.1.2补齐第三个圆环模型，并按用户建议试验全身动作统一。实际效果待游戏验收。','0.1.2提灯及圆环已由用户确认通过，移动动作未通过。0.1.3修复原版移动附加引用被误判的问题，保留有效引用并沿用原生管理；移动效果仍待复测。')
s=s.replace("'10000 native gesture fixtures plus 10000 body phase/mask/owner/lifetime copies'","'10000 native gesture fixtures plus 10000 body copies; captured optional-reference regression and dead/foreign reference rejection'")
p.write_text(s,encoding='utf8')
p=ROOT/'README.md';s=p.read_text('utf8');a=s.index('当前交付：');b=s.index('## 功能与使用',a)
s=s[:a]+'''当前交付：**0.1.3 移动引用修复测试版，游戏 1.0.0.2850**。用户已确认 0.1.2 提灯、圆环正常，移动时仍举右手。本版只修复动作绑定过滤：原版移动会携带有效附加引用，旧版要求为空导致同步未执行。全身同步方案继续，动作效果待复测。

安装包：[提灯按需显示-0.1.3-2850-测试版-DMM.zip](dist/提灯按需显示-0.1.3-2850-测试版-DMM.zip)。提灯模型、圆环、透明度和照明相关实现与已验收 0.1.2 逐字节一致。

''' +s[b:]
s=s.replace('本版并未在游戏中执行新的全身同步逻辑。','本版并未在游戏中执行修正后的同步逻辑。新增回归测试覆盖实际失败移动键 F800EA98 与有效非空附加引用，并验证失效、零计数、错误类型引用仍被拒绝。')
s=s.replace('build/candidate-0.1.2/','build/candidate-0.1.3/')
p.write_text(s,encoding='utf8')
p=ROOT/'research/README.md';s=p.read_text('utf8');s+='''

## 0.1.3 具体失败原因与修复

用户确认0.1.2提灯及圆环正常，但移动仍举右手，静止动作未单独确认。PID1356加载哈希与0.1.2匹配：BodyFollowed=0、Replaced=2、Unresolved=8、Rejected=0，说明移动同步未实际执行。生产只读读取器stage3绑定校验失败，key F800EA98；新提取basic_lower.paac的完整动画路径为cd_phm_basic_00_00_nor_move_walkfast_f_ing_00.paa，本身符合白名单。见feedback-0.1.2.json、lower-rejected-key.json。

用户重进后PID37568，body-failure-20260911T201357614351Z.jsonl捕获移动带非空reference80（普通慢走与其他移动均出现），旧binding要求reference80为空，直接拒绝。body-reference-evidence-0.1.3.json核对接口表RVA5A523E0、+15未失效、+10引用计数2/3；节点5与当前package节点表地址一致。RTTI未能解析，不给此引用虚构具体业务类型。

0.1.3只改变binding中该项条件：空reference80仍允许；非空时要求精确接口表、未失效、正引用数；reference70仍未适配而拒绝。上层原引用由已有OwnedRequestCopy正常保留和释放；不清空、不改指向，也不把下层附加引用移植到上层。下层原请求原样执行。其他全身跟随逻辑沿用0.1.2。测试用捕获的F800EA98路径及引用结构复现旧失败，验证新通过，同时拒绝死引用/零计数/错误类型/reference70未知。

0.1.2完整提灯读取头、透明度策略及runtime.cpp逐字节一致的校验纳入verify.py。当前打包记录在../build/candidate-0.1.3/，完整移动姿势及BodyFollowed计数增长仍待用户加载新包实测，不宣称已游戏修复。
''';p.write_text(s,encoding='utf8')
