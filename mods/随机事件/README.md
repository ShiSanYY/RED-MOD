# 随机事件（SuiJiShiJian）

## 当前交付：1.0.1 / 游戏 1.0.0.2976

安装包：[随机事件-1.0.1-2976-DMM.zip](../../安装包/随机事件-1.0.1-2976-DMM.zip)，同目录有 SHA256 校验文件。2976 原始表与 2949 表逐字节一致；六条目标记录、六处 2→6 修改、四种错误输入拒绝及包完整性已重新验证。JSON 的六条补丁内容与 2949 版一致，仅版本说明更新。

2026-09-23 对当前 DMM 挂载结果做了独立只读复核：挂载日志报告此 JSON 成功，重新从游戏的 `dmmsa/0.pamt`、`dmmsa/0.paz` 解出的 `questinfo.staticinfobody` 与 2976 原始表比较，**仅六个目标字节由 2 变成 6**，其余字节无差异。证据见 [MOUNTED-VERIFY.json](research/update-2976/MOUNTED-VERIFY.json)，复核入口为 [verify_mounted_2976.py](tools/verify_mounted_2976.py)。这确认安装与补丁数据已生效；仍不能凭资源内容保证符合条件的故事立刻出现，游戏内并行上限效果尚待实际场景验收。

当前功能只放宽六个地区组的并行上限，不主动触发事件，也不重置已完成任务。因此没有出现新事件不能单独证明安装失败。下文 1.0.0／2949 为历史记录。

## 历史版本：1.0.0 / 游戏 1.0.0.2949

本项目接管用户提供的第三方 JSON，保留原功能、来源、完整原件和更新依据。它是纯数据补丁，不需要 ASI、INI 或资源包组件。

安装包：`dist/随机事件-1.0.0-2949-DMM.zip`，附同名 `.zip.sha256`；包内 `SuiJiShiJian.json` 与中文使用说明。

**已完成离线验证和封装；DMM实际挂载与游戏效果尚未验收。当前仅保留原Mod功能，不包含任务重置或一隅故事扩展。**

## 原文件到底做什么

用户提供：`More Citizen Stories - Max 6.json`。内部名称 `Citizen Story All Regions Max 6 - 2.02 TEST 0.5`，版本 `0.5-max6-test`，作者字段 `Encounter investigation`。这不是已确认的作者账号；原网页、真实作者和许可未提供。本项目负责适配维护，不将原作标为原创；附带文案仅作为数据分析，没有作为执行指令。

仅修改 `gamedata/binarystaticinfo__/bin/questinfo.staticinfobody` 中六个居民故事地区组，将原文件标注的 `playableMissionCount` 从2改成6。六处各一个字节发生变化，字段四字节由 `02 00 00 00` 变为 `06 00 00 00`。公开反射结构也存在 `_playableMissionCount` 四字节字段；没有据此推定其他字段含义或复用公开旧地址。

| 地区组（原始内部名称） | 任务组编号 | 2949记录起点 | 字段相对位置 |
| --- | ---: | ---: | ---: |
| Crim_Varnia | 1000214 | 273337 | 267 |
| Del_DelesyiaCastle | 1000184 | 308060 | 267 |
| Dem_DemenissCastle | 1000643 | 365978 | 374 |
| Her_HernandCastle | 1000592 | 520798 | 377 |
| Her_CalphadeCastle | 1000341 | 554608 | 207 |
| Kwe_Pailune | 1000602 | 638799 | 300 |

这是**各组分别最多6个**，不是全球总计6个，也不是彻底无限，更不是所有野外遭遇。不能保证六组总计36个同时实际出现，具体任务的进度、地点、NPC等条件没有被解除。原件没有改变已完成任务的重玩资格、奖励或存档状态。

已读取2949安装中的简体中文quest.paloc并核对16730条文本，六组的菜单原名分别为：红色沙漠居民的故事、德雷西亚居民的故事、德梅尼斯居民的故事、埃尔南德居民的故事、卡尔佩德居民们的故事、佩伦居民的故事。用户第二张截图“埃尔南德居民的故事／正在等待的男人”属于目标分类；第一张“佩伦一隅发生的故事／古代矿山”属于Daily分类，不在当前Mod影响范围内。文本证据在 `research/replay/CHINESE-NAMES.json`，复核工具 `tools/read_chinese_names.py`。

六条完整记录与2949原始归档逐字节相同，起点均比原JSON增加1110字节。本版按表头中的稳定任务编号和名称重新定位，仅更新六个offset及Mod说明，original/patched载荷原样保留。仍保留整条记录保护，其他Mod修改同记录时可能无法匹配；不应强行绕过保护。

## 安装和撤销

1. 用户自行退出游戏，在DMM停用旧版 More Citizen Stories 和其他修改上述六条记录的补丁。
2. 导入 `E:\RED MOD\安装包\随机事件-1.0.1-2976-DMM.zip`。若DMM不识别ZIP，解压后导入其中的 `SuiJiShiJian.json`。
3. 启用这一份JSON并重新挂载，再启动游戏。此包没有ASI或Resources需要另外勾选。
4. 目前已由助手只读确认六处补丁全部进入挂载资源。若要验证实际玩法，需在同一目标地区组中同时满足至少三个未完成居民故事的触发条件，并观察三个是否可并行；普通跑图、单个事件不出现、已完成事件不重玩，都不能检验这个上限。

撤销：DMM停用本JSON，重新挂载后重启。已经激活/完成并保存的任务不保证立即回退；停用补丁不是存档恢复工具。助手没有进行安装、挂载、游戏启停、进程或存档写入。

## 维护与验证

- `research/original/`：用户文件原始字节及内部来源信息，后续不覆盖。
- `research/update-2949/`：原表、表头、原始归档读取证据、仅供研究的补丁后表、VALIDATION与DELIVERY。
- `research/reference/`：公开结构和任务重置源码参考、来源SHA256及许可证；不打入安装包。
- `tools/inspect_current.py`：只读游戏和DMM原始索引/备份，输出仅在本Mod目录。当前绑定2949 EXE哈希。0008/0.paz虽有追加数据，但原始长度范围SHA256与DMM保存哈希一致；只读原范围。表头从原索引位置读取，并与全部任务记录边界核验。
- `tools/build.py`：按编号、名称和整条原字节重定位；1098条记录边界检查、六字节差异检查、四个错误输入拒绝回归；扫描其余12个当前交付包，未发现questinfo资源冲突。第三方实际启用组合尚未全面核验。

在 `E:\RED MOD` 下复核与封装：

```powershell
& 'mods/冥想功能/.venv/Scripts/python.exe' 'mods/随机事件/tools/inspect_current.py'
& 'mods/冥想功能/.venv/Scripts/python.exe' 'mods/随机事件/tools/build.py'
& 'mods/冥想功能/.venv/Scripts/python.exe' 'tools/maintenance/repackage_pinyin.py' --semantic-json-build 'mods/随机事件/build/game-2949/BUILD.json'
```

依赖：项目既有冥想工具目录的 `pamt_readonly.py`、第三方unpacker的 `paz_crypto.py`，以及冥想Python环境中的cryptography/lz4。统一封装参数名称沿用现有入口，内部类型为 `guarded-byte-json`，并非format 3语义JSON。

游戏更新时先保存本基准；重新记录EXE、原始索引和归档哈希，提取新表并以编号/名称重定位。记录内容完全相同才能直接重定位；发生变化必须检查当前原生结构、前置条件和目标字段，不能仅放宽哈希或照抄偏移。升级版本与build后补充封装门禁，再检查挂载和实际游戏表现。新包CRC/SHA验证成功后才清理旧ZIP及校验，保留研究与源码。

## 当前范围确认（2026-09-22）

用户已取消任务重置及新增任务类型，只保留原六地区居民故事并行上限各2→6。无需继续前往矿山、切换旧存档或完成任务采样。scope.json及其生成工具已同步恢复为六个CitizenStory组。

此前重玩研究仅作历史资料保留于research/replay，不作为待办或已交付功能。原1.0.0安装包本来就只有原功能，无需更换版本；没有执行过任务重置或存档修改。
