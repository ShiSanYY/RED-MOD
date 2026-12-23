from package_updates import ROOT,NAMES
import json,re
summaries={
 '火枪免装弹':'跳过玩家火枪装弹动作及等待，保留逐次按键射击。',
 '取消收武器警惕状态':'收起武器时使用普通待机和移动，拔出武器保持原版。',
 '无限生存与风雨项链零冷却':'无限血量、耐力、勇气；风雨项链零冷却；保留原有独立开关及死亡保护范围。',
 '冥想功能':'F11 入场、空格加速；首次随机舞剑，随后按编号循环；保留原有冥想和恢复功能。'}
checks={
 '火枪免装弹':'装弹表未变；播放函数及调用关系静态对照通过；生产保护条件、3000次桥接回归、20组新版原生播放回放、独立宿主拒绝检查通过。',
 '取消收武器警惕状态':'四张动作表未变；条件求值函数流程对照通过；11组条件保护、3000次桥接回归、独立宿主拒绝检查通过。',
 '无限生存与风雨项链零冷却':'六份相关资源未变；角色归属、资源边界、6000次桥接、15000次分支与输出、64种配置、启动分配器及实际ASI拒绝错误宿主检查通过。受保护提交函数入口参数与覆盖指令已核对，未宣称整个受保护函数完全等价。',
 '冥想功能':'菜单服务字段由0x8C8改为0x8D0，并重新定位对应调用返回位置；29组C++回归、新版原生装备启停夹具、12类实际ASI独立加载检查通过。真实游戏中仅以只读方式验证了时钟、装备、菜单读取器和入口指令。五套舞剑流程文件的存储内容有变化，候选继续调用游戏自己的资源，不携带旧资源。'}
for name,(product,version) in NAMES.items():
 mod=ROOT/'mods'/name;readme=mod/'README.md';old=readme.read_text('utf-8-sig')
 history=mod/'docs/历史说明-2760.md'
 if not history.exists():
  old=re.sub(r'\]\((?!https?://|#)([^)]+)\)',lambda m:'](../'+m[1].replace('dist/','dist/历史版本-2760/',1)+')',old)
  history.write_text('> 历史记录：以下说明仅对应旧游戏1.0.0.2760，不是当前安装指南。历史包移入dist/历史版本-2760。\n\n'+old,encoding='utf8')
 package=f'{product}-{version}-2850-candidate-DMM.zip'
 buildcmd=('../../tools/maintenance/build_simple_update.ps1' if name in ['火枪免装弹','取消收武器警惕状态'] else 'tools/build_update_2850.ps1')
 text=f'''# {name}

当前：**{version} 新版候选**，适配游戏 EXE **1.0.0.2850**。本地及只读检查通过，**新版实际游戏效果尚未验收**。

## 安装包

[下载本次 DMM 安装包](dist/{package}) · [校验值](dist/{package}.sha256)

{summaries[name]}

由你在 DMM 中禁用旧版、导入并启用本次 ZIP，再按 DMM 流程挂载并重新启动游戏。不要同时启用旧版或旧测试模块。助手没有部署、注入或退出游戏。

撤销：在 DMM 中禁用本 Mod，重新挂载并重启游戏。不要在运行中热卸载。

## 本次验证

{checks[name]}

新 EXE SHA-256：`bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e`。保留完整版本及指令保护，不兼容版本自动拒绝启用。游戏目录与手动存档未改动。

## 文件导航

- `dist/`：本次安装包；`dist/历史版本-2760/`：旧游戏包，不能用于新版。
- [本次源码](src/game-2850/)：2850候选；其余原始源码作为2760维护基线保留。
- [本次适配记录](research/update-2850/README.md)：地址与字段证据、只读结果、交付校验。
- [构建入口]({buildcmd})：仅输出到项目内；已发布目录禁止覆盖。
- [历史说明](docs/历史说明-2760.md)：旧版验收、既有需求和技术限制。

构建工具使用冥想目录现有 Python/Zig。公共只读适配与打包工具位于项目 `tools/maintenance/`；第三方源码与许可继续保留在原位置。所有 `build/` 中间产物可按构建入口重新生成，不要将研究资料或源码当成安装包。
'''
 if name=='冥想功能':text+='''
## 按键配置

新版包中的 `CrimsonMeditation.ini`：

```ini
[Keys]
EnterMeditation=0x7A
Accelerate=0x20
```

F11=122=0x7A；空格=32=0x20。支持十进制与十六进制。配置缺失或无效时回退F11／空格；修改后重启生效。首次舞剑随机，随后00→01→02→03→04循环。日常背盾隐藏、Esc拦截、提示隐藏仍不包含在本Mod内。
'''
 if name=='无限生存与风雨项链零冷却':text+='\n原有未验证范围继续保留：实际角色切换、全部死亡路径及其他Mod组合。本轮没有补做已被用户跳过的切换、坠落、溺水或即死验收。\n'
 readme.write_text(text,encoding='utf8')
 (mod/'research/update-2850/README.md').write_text(f'''# 2026-09-12 / 游戏2850适配记录

{checks[name]}

交付：{version}候选。未将静态/离线通过等同于实际游戏功能验收。入口指令与运行中游戏已只读核对。未注入新Mod，未更改游戏源文件，测试后游戏保持运行。

- `static-audit.json`、`data-map.json`：初步候选定位，单独不能视为适配结论。
- `flow-comparison.json`、`extra-flow.json`、`protected-flow.json`：后续函数对照，明确记录不同与未展开路径。
- `applied-map.json`：实际应用到本次独立源码的地址映射。
- `resources.json`：仅相关资源的新版索引与内容对比。
- `live-code.json`：运行中游戏入口与固定EXE的一致性。
- `delivery.json`：本次ZIP、ASI、源码输入的SHA-256。
- `../../build/update-2850/BUILD.json`：构建/验证记录。冥想另有`live-production-readers.json`和`field-changes.json`。

公共维护工具在项目`tools/maintenance/`。原2760的源码、唯一研究证据和维护备份继续保留；旧交付包已移到`dist/历史版本-2760/`。
''',encoding='utf8')

rows=[]
for name,(product,version) in NAMES.items():
 rows.append(f'| [{name}](mods/{name}/README.md) | {version}候选 | [DMM安装包](mods/{name}/dist/{product}-{version}-2850-candidate-DMM.zip) |')
(ROOT/'README.md').write_text('''# 红色沙漠 Mod 项目

2026-09-12：四个 Mod 均已生成针对游戏 **1.0.0.2850** 的更新候选。**本地及只读检查通过，实际游戏效果待验收。** 冥想改为 **F11** 触发，空格加速。

| Mod | 本次版本 | 安装包 |
| --- | --- | --- |
'''+'\n'.join(rows)+'''

仅将表中的DMM ZIP导入管理器。禁用旧版后启用新版，按DMM流程挂载并重启游戏；当前正在运行的游戏尚未加载这些新候选。助手不自动部署或退出游戏。

## 怎么找文件

- `mods/`：仅四个正在维护的Mod，每个目录先读README。
- 各Mod的`dist/`：本次安装包；`dist/历史版本-2760/`：旧版包。
- 各Mod的`src/game-2850/`：本次源码；原源码保留作为旧版维护基线。
- 各Mod的`research/update-2850/`：本次证据与交付校验。
- `archive/`：已取消背盾项目的压缩研究记录，不是安装包。
- `tools/maintenance/`：本轮公共检查、构建辅助、打包与清理记录。

已清理约5.79GiB旧编译缓存、中间文件和重复恢复目录。保留当前源代码、共享Python/Zig环境、第三方依赖和许可证、必要旧版研究及失败记录。清理明细见[删除记录](tools/maintenance/cleanup-2026-09-12.json)和[整理记录](tools/maintenance/organization-2026-09-12.json)。

游戏源目录严格只读，项目要求见[AGENTS.md](AGENTS.md)。本轮只读采集使用PROCESS_VM_READ，未注入新Mod、修改游戏资源或手动存档。
''',encoding='utf8')
(ROOT/'archive/README.md').write_text('''# 已取消的项目

`已取消-背部盾牌隐藏-研究.zip`保留该已取消功能的213份研究、源码、必要副本和说明；`已取消-背部盾牌隐藏-校验.json`记录逐文件SHA-256。旧构建目录未打入归档。

这是项目内维护资料，不是DMM安装包。仅在确需查历史时解压到项目内新的空目录。不要解压或安装到游戏源目录。当前冥想继续不含日常背盾隐藏。
''',encoding='utf8')
print('Updated four mod READMEs, root navigation, and archival notes.')
