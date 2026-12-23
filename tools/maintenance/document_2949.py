"""Write version-bound delivery notes from the completed integrity receipt."""
from release_2949 import *

def link(path):return '<'+path.resolve().as_posix()+'>'

def main():
    final=read(OUT/'FINAL-INTEGRITY.json');assert len(final['packages'])==12
    rows=[]
    for mod,record in zip(MODS,final['packages']):
        m=ROOT/'mods'/mod;p=ROOT/record['package'];assert sha(p.read_bytes())==record['sha256']
        title=record['name'];v=record['version'];test='（扩展测试版）' if mod==TEST else ''
        rows.append(f"| {title}{test} | {v} | [DMM ZIP]({link(p)}) |")
        block=f'## 当前交付：{v} · 游戏 2949{test}（2026-09-22）\n\n'
        block+=f'[安装包]({link(p)}) · [SHA256]({link(p.with_suffix(".zip.sha256"))}) · [适配记录]({link(m/"research/update-2949/README.md")})\n\n'
        block+='已完成新版编译、相关本地回归、原生字节/资源及安装包完整性检查。原配置和替换资源保持更新前内容。**本版ASI实际初始化、游戏功能、组合与画面验收待完成**；原版进程只读预检不等于本版ASI已加载。\n\n'
        if mod==TEST:block+='保留扩展测试状态：幻影改色未修复，凝神身体流光全角色改红未实现，二段跳、水上奔跑、武器拖尾及其他绿叶未全部覆盖。此次只适配游戏更新。\n\n'
        if mod=='冥想功能':block+='F10无篝火、F11有篝火保持原设计；已选武器位置和角度基准保留。修正一个动作名称校验值被误当地址迁移的旧问题。\n\n'
        if mod=='无限生存与风雨项链零冷却':block+='保留上一版新增的马匹耐力功能及原配置。\n\n'
        if mod=='取消宠物自动拾取':block=block.replace('本版ASI实际初始化、游戏功能、组合与画面验收','本版JSON挂载、游戏功能与组合验收').replace('原版进程只读预检不等于本版ASI已加载。','保留原作者Quackers24署名，当前10798条记录中仅目标1000069发生语义变化。')
        block+='安装：用户自行退出游戏后，在DMM停用旧版同功能包，导入本包并启用一份及配套Resources，重新挂载后启动。撤销：DMM停用本包及配套资源，重新挂载后重启。助手不自动部署。\n\n以下为历史记录；旧包已按长期规则清理，旧链接和验收结论不代表当前版本。\n\n'
        file=m/'README.md';old=file.read_text('utf-8-sig');head,_,body=old.partition('\n')
        assert '当前交付：'+v+' · 游戏 2949' not in old
        file.write_text(head+'\n\n'+block+body.lstrip(),encoding='utf8')
        notes=f'# {title} {v}：2949适配\n\n'
        notes+=f'当前包：[{p.name}]({link(p)})。包SHA256：`{record["sha256"]}`。EXE：1.0.0.2949，SHA256 `{NEW_HASH}`。\n\n'
        notes+='- 更新前包、配置、资源与实际源码保存在 `build/before-update-2949/`，哈希见 `BASELINE.json`。\n'
        notes+='- 当前构建与输入哈希：`build/game-2949/BUILD.json`；当前封装清单：`build/game-2949/PACKAGE.json`。源码在 `src/game-2949/`；JSON Mod以构建脚本与payload为准。\n'
        notes+='- `RESOURCES.json`将当前干净资源绑定到DMM原版备份索引、归档、精确路径及提取哈希；已覆盖的原生表保持或重新定位后验证。\n'
        notes+='- `DELIVERY.json`记录最终条目哈希与验收范围，`CLEANUP.json`记录新包全部通过后删除的旧安装包。源码、依赖和研究证据保留。\n'
        notes+=f'- 共用原生证据、钩子及资源兼容审计、只读现场与限制：[总体记录]({link(OUT/"README.md")})。\n\n'
        notes+='本地回归与原版进程预检通过不等于实际Mod已初始化。此次未部署、未写游戏进程/源目录/存档，未启动或退出游戏。实际加载、最终效果及组合仍待用户通过DMM安装后验收。\n'
        if mod==TEST:notes+='\n本包保留0.2.0已声明的不完整功能范围，未修复的幻影改色、身体流光及其余未覆盖特效不因版本适配变为已完成。详见README历史功能清单。\n'
        (m/'research/update-2949/README.md').write_text(notes,encoding='utf8')
    install='# 游戏2949 Mod安装清单\n\n适配《红色沙漠》EXE **1.0.0.2949**。12个包已封装并校验：10个原有ASI、劲法扩展测试ASI及取消宠物自动拾取JSON。实际加载和游戏效果仍待验收。\n\n| Mod | 版本 | 安装包 |\n| --- | --- | --- |\n'+'\n'.join(rows)+'\n\n'
    install+='1. 自行退出游戏，在DMM停用各Mod旧版；劲法若不需要测试可不启用。\n2. 导入需要的新版ZIP，仅启用一份同功能Mod；包含Resources的包同时更新配套资源，重新挂载。\n3. 启动游戏，进入克里夫可自由活动的场景；先下马、收武器站定，告诉助手“新版已安装并进入游戏”，可合并检查所有已启用模块的初始化。\n\n'
    install+='原配置逐字节保留，冥想与马上位置基准保持。F10无篝火、F11有篝火未改变。劲法仍有已知未实现功能，见其README。一次性存档装备齿轮工具不属于本次安装包范围，仍只支持2944，不能用于2949。\n\n'
    install+='撤销：DMM停用相应Mod及配套Resources，重新挂载并重启。旧安装ZIP在全部新包校验后清理，更新前源代码、配置、资源仍保存在各Mod的`build/before-update-2949/`。\n\n'
    install+=f'[适配证据与待验证项]({link(OUT/"README.md")}) · [最终完整性清单]({link(OUT/"FINAL-INTEGRITY.json")})\n'
    (ROOT/'2949版本安装清单.md').write_text(install,encoding='utf8')
    (ROOT/'README.md').write_text('# 红色沙漠 Mod 项目\n\n当前适配游戏：**1.0.0.2949**。12个安装包已完成更新、封装及完整性检查，其中劲法颜色调整保持扩展测试版。新版实际加载、游戏功能与组合效果待验收。\n\n[查看12个安装包及安装步骤](2949版本安装清单.md)\n\n[适配证据与验证范围](research/update-2949/README.md)\n\n各Mod独立保存源码、构建脚本、配置和研究记录。游戏源目录严格只读，助手不自动部署。旧安装包在全部新包校验成功后清理，源码、依赖及证据保留。长期规范见[AGENTS.md](AGENTS.md)。\n',encoding='utf8')
    oldlist=ROOT/'2944版本安装清单.md';s=oldlist.read_text('utf8');oldlist.write_text('> 历史清单：当前版本见 [2949安装清单](2949版本安装清单.md)。2944旧安装包已在2949全部校验成功后删除，以下链接仅为历史记录。\n\n'+s,encoding='utf8')
    notes='''# 2949适配与交付记录（2026-09-22）

已生成12个包并完成CRC、逐条目SHA256、UTF-8侧车、ASI/INI同名与资源路径检查。当前11个ASI与一个JSON的版本及精确二进制哈希见 FINAL-INTEGRITY.json。劲法保持不完整功能测试状态。统一入口：`tools/maintenance/repackage_pinyin.py --update-2949 prepare` / `release`。

## 基准与实际改动

- EXE 1.0.0.2949，SHA256 `a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a`。旧2944与新2949分开保留；不得放宽哈希去加载其他构建。
- 更新前12个包逐文件冻结；各Mod `build/before-update-2949/`保留源码、配置、资源与位置基准。配置和Resources/files与冻结包逐字节相同，资源清单版本元数据更新；不将新现场采样替换用户位置基准。
- 11个ASI在隔离的src/game-2949编译。地址、保护字节、原生调用/类型及相关资源核对后迁移；取消警戒的11个精确条件按新版动作表重新生成，不复用变动的数组位置。
- 修正上次迁移的历史错误：`cd_seq_skill_learned_basic_01`的名称哈希0x03e44328曾被误当RVA迁为0x3f35098。本轮从原生名称算法独立重算16项，恢复名称哈希，删除错误映射，防止继续当地址迁移。
- 冥想F10无篝火、F11有篝火不变；保留武器安放基准及用户保存的马匹参考，保留无限生存1.0.8的马匹耐力功能。劲法原来未实现的幻影/身体流光/其他覆盖问题仍未实现。
- 取消宠物自动拾取保留Quackers24署名，核对10798条记录、目标键1000069和独立原生!CheckNone()供体，夹具重建仅一项变化。

## 验证分层

1. 离线：全部ASI编译及各自相关回归通过；122处字节保护匹配；52个入口的保守覆盖区间无跨Mod重叠。共享时间虚表协调另有双加载顺序夹具，不因入口列表无重叠而跳过。63条替换资源实际路径无跨包冲突。
2. 独立语义：当前PE反汇编、RTTI/vtable邻位及控制流证据校验环境、演出、资源提交和变换字段；当前资源表按稳定键与精确路径定位篝火12828。5份原生舞剑PASEQ主体值有变化，结构、字符串和索引相同；不把旧主体值复制回新游戏。提灯fire1照明与fire2粒子分别核对。SEMANTIC-GATES执行3个历史短字节保护和旧篝火编号的拒绝检查。
3. 正常宿主路径：实际生产observer_host/技能host_ok代码针对新EXE接受、旧EXE拒绝；没有调用ASI初始化或安装钩子，不能称为游戏加载成功。
4. 只读现场：用户启动PID29508，未加载ASI。138项代码原字节、资源提交常量及时间注册状态通过；生产冥想只读读取器的生命周期、演出上下文、装备、菜单、输入、篝火、环境、天气及时间均通过，舞剑掩码31/闲置2047。仅PROCESS_VM_READ，无原生调用、写内存或注入。
5. 实际加载初始化：**未完成**。本版11个ASI均未通过用户安装后的真实初始化验证。
6. 用户画面/功能/组合：**未完成**。先前版本的成功不移交给本版。

## 仍需用户参与

后续检查时游戏进程已不在运行，助手没有退出游戏。弓、提灯、猫猫、技能的独立新读取器未完成本次现场补测；骑乘场景也没有用新版本重新采样。相关离线回归已完成。请用户安装新版后统一进入克里夫下马收武器场景，先核对所有初始化，再合并地面/骑乘、冥想F10/F11/F12、提灯照明、火枪和其他启用功能验收，避免反复安装。劲法只验收已包含功能，不将诊断回调计数当画面成功。

CrimsonRoute曾见于历史安装，PID29508没有任何ASI加载；第三方内部入口与加载顺序未全面验证。未知改写继续安全拒绝，不能宣称全部第三方兼容。

一次性存档装备齿轮添加工具仍绑定2944，未纳入12包升级；禁止直接用于2949。未部署、未写游戏源文件/进程/存档，未启动或退出游戏。

## 证据导航与维护

- BASELINE.json / 各Mod BASELINE.json：更新前包及冻结输入。
- relocation-evidence.json、REVIEWED-MAP.json、FLOW.json、resource-commit.txt：原生映射及语义来源；UNRESOLVED.json、EXTRA-GUARDS-PENDING.json是早期调查快照，最终解析状态见 RESOLUTION-STATUS.json，不是发布时仍未解决的清单。
- 各Mod RESOURCES.json、RESOURCE-REUSE.json：当前干净资源与旧资源逐文件比对，登记表不变才复用私有资源，不因名字相似推定可复用。
- SEMANTIC-GATES.json、GUARD-CHECKS.json、HOOK-RANGES.json、HOST-GATES.json：独立门禁；tests中的迁移常量仅用于回归，不能代替这些证据。
- LIVE-29508.json、LIVE-GATES.json、冥想research/update-2949/LIVE-READER.json：仅原版运行现场预检。
- 各Mod build/game-2949/BUILD.json及编译/运行日志：版本、源码和二进制绑定。
- FINAL-INTEGRITY.json、各Mod DELIVERY.json和CLEANUP.json：最终12包哈希、验证范围及验后清理；dist只保留当前包及SHA，劲法包在build/test-delivery。

后续修改必须重建对应独立证据和源文件哈希，并重新通过统一封装器；不得将本次只读预检或离线记录改写成游戏实测。
'''
    (OUT/'README.md').write_text(notes,encoding='utf8')
    maps=read(OUT/'relocation-evidence.json');early=read(OUT/'UNRESOLVED.json')+read(OUT/'EXTRA-GUARDS-PENDING.json')
    assert all(k in maps for k in early)
    save(OUT/'RESOLUTION-STATUS.json',{'early_candidate_snapshots':early,'resolved':{k:maps[k] for k in early},'unresolved_required_candidates':[],'excluded_non_rva':{'0x3f35098':'Historical migrated action-name hash; restored to algorithm-derived 0x03e44328'}})
    agents=ROOT/'AGENTS.md';s=agents.read_text('utf-8-sig')
    record='- 2026-09-22 2949适配交付：EXE1.0.0.2949 SHA a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a。11ASI+宠物JSON共12包完成编译、本地回归及统一封装校验；劲法0.2.1保留不完整测试状态。版本：弓1.0.3、火枪1.0.8、冥想1.7.21、警戒1.0.5、提灯1.0.6、生存1.0.9、猫猫0.2.2、技能0.3.9、马上0.2.19、比吉奥内0.6.7、宠物1.1.1。122字节保护、52入口、63资源路径通过；取消警戒条件重新定位，修正冥想动作名称哈希被误当地址的旧问题。原INI/资源及位置基准保留，F10无篝火/F11有篝火不变。PID29508原版只读预检及生产读取器通过，实际新版ASI加载、游戏功能/画面/组合均待用户DMM安装验收，不沿用旧验收。12新包全部CRC/SHA通过后清理旧ZIP及校验，源码/证据保留；劲法在build/test-delivery，其余dist。存档装备齿轮一次性工具仍仅2944、未适配。当前清单2949版本安装清单.md，证据research/update-2949/FINAL-INTEGRITY.json与README。未部署/写游戏源目录进程存档/启动退出游戏。\n\n'
    assert '2026-09-22 2949适配交付' not in s and '## 长期记录' in s
    agents.write_text(s.replace('## 长期记录\n','## 长期记录\n\n'+record,1),encoding='utf8')
    print('Documentation updated for 12 delivered packages; actual loading/gameplay pending.')

if __name__=='__main__':main()
