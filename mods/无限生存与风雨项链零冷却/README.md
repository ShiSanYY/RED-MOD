<!-- UPDATE-2976-FORMAL -->
## 当前正式版：1.0.10，游戏 1.0.0.2976

2026-09-24 用户确认本轮测试没有问题，无限生存 1.0.10 已转为正式版。ASI、INI、游戏资源与已测试包逐字节相同，仅包装说明更新；验收限于用户实际测试的场景。[正式 ZIP](../../安装包/无限生存-1.0.10-2976-DMM.zip) 与同名 `.zip.sha256` 均在项目根目录 `安装包/`。已在 DMM 安装对应测试版且运行正常时，无需重新安装；新装时仅启用一份同功能包。[转正校验记录](../../research/update-2976/FORMAL-PROMOTION.json)。
<!-- /UPDATE-2976-FORMAL -->



## 2976 维护候选（未交付）

`src/game-2976` 与 `build/game-2976/ShengCunHeLengQue.asi` 是 1.0.10 候选版，原功能和配置范围不变。资源提交入口由原生资源记录、请求寄存器及两处评估调用重新确认；相关代码保护、八组现有回归、当前版本宿主检查和编译通过。PID 4136 的只读检查确认当前人物资源表有 20 项且项链装备身份可读；本轮未在骑乘场景采样，也未执行生存值修改，见 `research/update-2976/VALIDATION.json`。新版 ASI 尚未加载，血量、体力、精神、马体力、项链冷却及组合效果待游戏验收。当前 `dist` 的 2949 包不适用于 2976，不要安装；候选只在项目内。撤销候选可删除 `src/game-2976`、`build/game-2976` 和本轮研究记录，旧包未改动。

<!-- UPDATE-2944 -->

2026-09-22补充：PID29428只读确认本版ASI已加载、哈希与交付一致，初始化状态正常。本次未单独验收全部游戏功能。详见[安装后验收记录](<E:/RED MOD/research/update-2949/ACCEPTANCE-20260922.json>)。

## 当前交付：1.0.9 · 游戏 2949（2026-09-22）

[安装包](<E:/RED MOD/mods/无限生存与风雨项链零冷却/dist/无限生存-1.0.9-2949-DMM.zip>) · [SHA256](<E:/RED MOD/mods/无限生存与风雨项链零冷却/dist/无限生存-1.0.9-2949-DMM.zip.sha256>) · [适配记录](<E:/RED MOD/mods/无限生存与风雨项链零冷却/research/update-2949/README.md>)

已完成新版编译、相关本地回归、原生字节/资源及安装包完整性检查。原配置和替换资源保持更新前内容。**本版ASI实际初始化、游戏功能、组合与画面验收待完成**；原版进程只读预检不等于本版ASI已加载。

保留上一版新增的马匹耐力功能及原配置。

安装：用户自行退出游戏后，在DMM停用旧版同功能包，导入本包并启用一份及配套Resources，重新挂载后启动。撤销：DMM停用本包及配套资源，重新挂载后重启。助手不自动部署。

以下为历史记录；旧包已按长期规则清理，旧链接和验收结论不代表当前版本。

当前交付：**无限生存1.0.8 / 游戏1.0.0.2944**。[DMM安装包](dist/无限生存-1.0.8-2944-DMM.zip) · [SHA256](dist/无限生存-1.0.8-2944-DMM.zip.sha256)。

新增当前骑乘马匹无限耐力，`ShengCunHeLengQue.ini` 的 `[Features]` 中 `InfiniteHorseStamina=1` 默认开启，0关闭，重启生效。独立于人物耐力开关；仅处理当前坐骑耐力，马匹血量及其他资源保持原版。上下马、换马重新识别；未知马型安全拒绝。支持已经核验的 `cd_r0002_00_horse` 外观族。

八组本地回归、128种配置组合、实际生产代码双端只读识别、现有十ASI初始化和安装包校验通过。**新版ASI尚未在游戏加载；持续疾驰、实际换马、特殊马型及组合效果待验收**，不把只读识别写成游戏效果通过。

方便时自行退出游戏，在DMM停用旧无限生存、导入新ZIP并重新挂载后启动。不要同时启用StaminaMaster或其他同功能马匹耐力插件。撤销：DMM禁用本Mod并重新挂载、重启，不热卸载。助手未部署、改写游戏源文件/进程/存档或启动退出游戏。

源码 `src/horse-stamina-1.0.8`；构建 `tools/build_horse_stamina.py`；统一封装 `tools/maintenance/repackage_pinyin.py --horse-stamina`（根目录调用，首次发布入口，已交付版本不可盲目重发）。1.0.7源码和配置基准保存在 `build/horse-stamina-baseline-1.0.7`，旧安装包已验后清理。详见[开发、参考源码及验证记录](research/horse-stamina/README.md)。下方为历史记录，不作为当前安装指引。
<!-- /UPDATE-2944 -->

# 无限生存

当前安装包：**1.0.6**，适配游戏 **1.0.0.2850**。

[DMM 安装包](dist/无限生存-1.0.6-2850-DMM.zip) · [SHA-256](dist/无限生存-1.0.6-2850-DMM.zip.sha256)

无限血量、耐力、勇气与风雨项链零冷却，保留原有独立配置及死亡保护范围。

## 2026-09-13 启动保护优化

与其余自制 Mod 共用进程级修改互斥，防止启动时在同一代码页并发改权限。覆盖 Hook 安装、禁用和回滚；冥想的输入导入表修改也参与。原功能、按键与配置沿用上一交付版。

本地双 DLL 并发测试、相关功能回归、错误宿主拒绝、包完整性与 SHA-256 已通过。**本版二进制尚未做游戏内组合验收**，此前版本的验收不自动扩展到本版。第三方 CrimsonRoute 未参与本协调协议，第三方组合仍需验证。

## 安装与撤销

关闭游戏后，在 DMM 禁用七个旧版和同功能测试版，导入本次七个新版，每个功能只启用一份，重新挂载再启动。可以按需选择功能，但参与本次优化的自制 Mod 应使用同批新版，避免混装旧二进制。撤销时禁用对应 Mod、重新挂载并重启，不热卸载。

ZIP 为中文名，ASI 为 `ShengCunHeLengQue.asi`；INI为`ShengCunHeLengQue.ini`，与ASI同名；日志名保持原样。本次未部署到游戏目录，未修改存档或退出游戏。

## 维护与证据

当前源码：`src/ini-name-1.0.6/`；构建及依赖：`build/ini-name-1.0.6/`。

公共保护代码及构建入口：[tools/patch-coordination](../../tools/patch-coordination/README.md)。统一封装仍使用 [repackage_pinyin.py](../../tools/maintenance/repackage_pinyin.py)，当前输入在 `build/pinyin-release/`。勿使用历史构建入口覆盖新版。

[本版验证](research/patch-coordination/VALIDATION.json) · [交付校验](research/pinyin-release/DELIVERY.json) · [上一版说明](research/patch-coordination/README-before-update.md)

旧安装包在新包全部校验通过后清理；改名前二进制、配置和输入记录保留于 `build/before-ini-name-1.0.6/`，旧实现源码、依赖及失败诊断仍保留。dist 仅含当前安装包与校验文件。

## 2026-09-13 配置同名更新

当前配置为`ShengCunHeLengQue.ini`，与`ShengCunHeLengQue.asi`同目录。运行时读取路径已同步修改，旧INI不会作为新配置读取；旧版自定义设置请复制到新文件中，重启生效。当前源码`src/ini-name-1.0.6/`，构建证据`build/ini-name-1.0.6/BUILD.json`；维护构建脚本为项目`tools/maintenance/update_ini_names.py`。改名版本本地读取测试通过，游戏内待验收；日志名保留。
