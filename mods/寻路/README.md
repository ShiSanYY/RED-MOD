## 当前状态：已停止开发（2026-09-24）

用户明确不再继续寻路 Mod。0.2.2 测试 ZIP 与 SHA 已从 `E:\RED MOD\安装包` 清理，没有 2976 正式交付包；旧源码、原件副本与失败诊断仅留作历史资料，不再开发、适配或封装。此前已在 DMM 安装的寻路包不会因此自动停用，用户可在 DMM 自行停用并重新挂载。下文是历史开发记录，其中的测试包链接已失效。

## 8.1.2 派生绘制版（2026-09-24，开发中）

用户声明已获 CrimsonRoute 原作者许可，并要求路线在拖动地图时沿用原版的低延迟绘制。先前 0.2.1 的独立透明窗口按约 150 毫秒轮询、整图重绘，已在游戏中出现拖图延迟、目标线消失、建筑目标不出线和读档追踪任务目标不出线。当前转向以用户提供的 CrimsonRoute 8.1.2 ASI 为基线制作单独的 `XunLu.asi`，保留其 Present 绘制和原有目标处理，在项目源码中加入道路起点与路线末端到目标的细直虚线。旧 0.2.1 仍是当前已安装测试版，派生版未经过游戏画面验收。

原件副本：[CrimsonRoute.asi](research/original-8.1.2/CrimsonRoute.asi)，SHA256 `4502838be362537d37e0b6b6991dad636d221204dd76290eab373e6810a9b7ce`；原作者及原版实现应继续署名，用户声明已取得使用许可。新增源码为 [connector_812.cpp](src/connector_812.cpp)，构建入口 [build_connector_812.py](tools/build_connector_812.py)，输出和差异清单在 `build/reuse-8.1.2/`。本版安装时不需同时启用原 CrimsonRoute，但 ASI 内仍含原版代码；完全自主源码化尚未完成。后续可以自行维护游戏版本适配，不保证任何游戏更新都只改少量地址。

离线已将旧版和 8.1.2 的原道路搜索、大小地图绘线函数逐函数对照；核心函数指令序列一致，调用点和新版局部字段经静态对齐。模拟原机码测试覆盖道路搜索、正常路线、起点和末端虚线、取消请求、无有效道路拒绝、两张地图绘制参数，以及 Windows PE 映射与异常展开；结果在 [CONNECTOR-TESTS.json](research/original-8.1.2/CONNECTOR-TESTS.json)。读档任务目标和建筑目标目前仅有原版处理流程的静态线索，必须在新包安装后作游戏内验证。游戏源目录、运行进程和存档均未由构建工具改动。

当前测试包：[寻路-0.2.2-2976-测试-DMM.zip](../../安装包/寻路-0.2.2-2976-测试-DMM.zip)，同目录有 `.zip.sha256`；ZIP SHA256 `16af5f238bae4136c81e4b0287041e6b8f22f83add60261ffc335920dea5b7fa`，ASI SHA256 `abd5d79add0b34da0d0d9f6c51c35621d16e446c04707811a511b8dcf584f48b`。旧 0.2.1 测试 ZIP 在新版逐项校验后已从统一安装包目录清理，源码与失败证据仍保留。由用户在 DMM 停用旧 XunLu 和原 CrimsonRoute，仅启用新包并挂载，然后自行重启游戏。先看读档时已追踪的任务目标，再点选建筑目标、拖动大地图、关闭地图看小地图、最后取消目标；反馈线条是否即时跟随、是否消失或错位。新包已通过 88 项离线检查，**实际加载、目标恢复和拖图延迟仍待游戏内验收**，交付记录见 [TEST-DELIVERY-0.2.2.json](research/original-8.1.2/TEST-DELIVERY-0.2.2.json)。

<!-- UPDATE-2976-TEST -->
## 独立重制方向（2026-09-23，0.2.1 历史）

用户要求寻路 Mod 完全脱离原版 CrimsonRoute；允许研究和参考其算法、实现思路，但新版运行及构建不得依赖、复制或改装其 ASI、INI、私有资源。游戏自身的道路资源和原生接口可以只读研究。当前独立版范围：大小地图显示道路实线路线，人物到最近有效道路起点、最后一个道路端点到目标位置均用细直虚线连接；两端虚线只指示方向，不证明直线可通行。不新增世界 3D 线、自动移动或快捷键等功能。历史 `original/`、`build/reuse-*`、`src/connector.cpp` 仅作旧版证据，不作为独立版构建输入。

已独立扫描当前 2976 游戏归档，定位到 1,701 个 `.road` 和 5,423 个 `.roadsector` 记录；按需复制的九份原生格式样本保存在 `research/standalone-2976/samples/`，索引、哈希及提取过程见 [GAME-ROAD-INVENTORY.json](research/standalone-2976/GAME-ROAD-INVENTORY.json) 与 [SAMPLES.json](research/standalone-2976/SAMPLES.json)。独立[路线计算核心](src/standalone/route_core.hpp)已在当前游戏原生 `worldmaproad` 样本上验证：19,362 条道路段连接 43,656 个三维点，C++ 测试复现约 14.9 公里的样本路线。已只读核对 2976 玩家坐标、大地图中心/画布/比例、小地图中心/尺寸及两个地图回调槽归属；两组原生世界点→画布点验证独立投影误差小于0.001画布单位，见 [实机字段核对](research/standalone-2976/MAP-LIVE-VALIDATION.json)。用户取消目标前后，游戏日志及原生对象双态记录确认 `+0x3c` 为目标有/无标志，见[目标状态对照](research/standalone-2976/TARGET-STATE-DIFF.json)。原生小地图比例已读到3.333375，独立公式重放旧版成功画面起点误差0.0011像素；当前游戏的角度字段与76条旧版成功画面日志也核对一致，见[小地图投影重放](research/standalone-2976/MINIMAP-PROJECTION-REPLAY.json)和[旋转证据](research/standalone-2976/MINIMAP-HEADING-CONTRACT.json)。两端虚线的大小地图离线绘制回归已通过；当前保存的目标可接入末端约222米的虚线。**独立 ASI 已编译并封装为仅供游戏内验收的测试包，实际加载、画面、菜单隐藏与组合表现均待验证，不是正式版。**研究进度见 [独立版记录](research/standalone-2976/README.md)。

当前测试包统一放在 `E:\RED MOD\安装包\寻路-0.2.1-2976-测试-DMM.zip`，同目录有 `.zip.sha256`。0.2.0实机加载后，DMM只把ASI放到游戏bin64，导致外置道路图未找到、地图没有线；0.2.1将原道路图逐字节内置于ASI，不再依赖外置数据文件。使用前在 DMM 停用旧 XunLu、原 CrimsonRoute 及其他同类寻路包，导入此 ZIP、启用并挂载，随后由用户自行重启游戏。先在大地图设置目标，核对道路青色实线和起终两段白色细虚线，再关闭大地图核对左下角小地图，最后取消目标确认旧线消失。出现无线或错位时，运行日志位于 `%LOCALAPPDATA%\XunLu\XunLu.log`。小地图当前只允许已核对的2560×1440布局，其他分辨率安全隐藏。撤销：DMM停用本包、重新挂载并由用户自行重启；不在游戏运行时热卸载。测试 ZIP SHA256 `9bbe29bb0f517d86e852db5d17e03f404659fd4e394e17c634008a692b7a08f4`；逐项校验见[测试交付记录](research/standalone-2976/TEST-DELIVERY-0.2.1.json)。新版仍待实机地图画面验收。

## 2976 实机失败：0.1.2 已撤出交付

用户实际安装 0.1.2 后反馈“地图完全没有线”。PID4676 中 ASI 已加载、目标事件已收到、大小地图回调也安装，但运行日志显示人物位置契约不可用、世界地图布局无效、小地图比例尺为 0、路线点数及绘制提交均为 0。[实机失败记录](research/update-2976/LIVE-FAILURE.json)与旧离线门禁结果分开保存。0.1.2 只是为旧版二进制改了部分地址，未完成新版人物和地图数据结构适配；失败的0.1.2测试 ZIP 与校验文件已从 `E:\RED MOD\安装包` 撤出，新0.2.1独立测试包不能继承其游戏验收。DMM 中若仍启用 0.1.2，须先停用；助手未改动 DMM 或游戏文件。

旧版原始 ASI/INI、0.1.2 构建、补丁脚本和日志诊断保留。后续需以新版原生结构和实际地图/人物读取证据重新适配，不能把离线地址检查通过当作画面验收。原作者已发布 [CrimsonRoute 8.1.2](https://www.nexusmods.com/crimsondesert/mods/3175?tab=files)，它可作为研究和临时替代方向，但与本项目限定的“道路实线及两端细虚线”范围并不自动相同，不能未经验证直接更名为 XunLu 交付。

本轮保留用户最后确认的功能范围与配置。已退役的两款 Mod 不参与本轮更新。候选以本节及[2976 统一验收清单](../../research/update-2976/2976联合验收清单.md)为准；下文的旧版本说明保留作历史记录。
<!-- /UPDATE-2976-TEST -->

# 寻路（XunLu）

历史交付：**0.1.1 / 游戏1.0.0.2949，正式版，仅适用于旧游戏构建**。当前2976请使用文首的0.2.1独立测试包。

正式包只更新使用说明；ASI、INI及来源声明与用户验收的0.1.1测试包逐字节相同，已安装该测试包无需重装。

用户最终范围：当前位置无法正常接入路线，或原路线检查拒绝时，尝试最近的可用道路起点。仅“当前位置→道路起点”显示细直虚线；道路起点→终点继续正常显示。保留原道路算法及道路内部通行检查，不在道路中间补虚线。只有大小地图指引；快捷键、手动绘线、世界3D线、自动移动和镜头控制继续禁用。

安装包：[寻路-0.1.1-2949-DMM.zip](dist/寻路-0.1.1-2949-DMM.zip)，同目录有UTF-8 SHA256侧车校验。

## 安装与检查方法

1. 在DMM停用旧寻路，导入上面的新ZIP并启用、挂载，然后由用户自行重启游戏。不要同时启用原CrimsonRoute或其他同类寻路Mod；XunLu.asi和XunLu.ini成对更新。
2. 站在离路位置，用原生地图设置道路附近的目标。查看大地图：人物到道路起点应为细虚线，之后为正常道路路线；缩放和拖动应保持对齐。
3. 关闭地图检查小地图；走动和转向，观察补接是否跟随人物。回到道路检查正常路线，再换目标、取消目标，检查旧线清除。
4. 同时观察其他常用Mod功能。发生异常时反馈对应步骤即可，日志中的XunLuConnector记录候选起点和失败原因，供助手只读核查。

虚线仅为方向提示，不代表该直线可通行。当前加载的道路图内，按三维距离选最多32个最近候选，逐一交由原寻路和原道路边检查验证；仍无有效道路段时不画虚构路线，不保证所有位置都出线。目标末段继续沿用原Mod逻辑。

撤销：DMM停用寻路、重新挂载并自行重启。不在游戏运行时热卸载。助手未部署游戏目录，未写游戏进程、源文件或存档，未启动或退出游戏。

## 验证状态

- 本版107项离线检查通过：原机码寻路、有效道路起点重试、三类道路资格、断开道路跳过、内部异常陡边拒绝、取消请求、正常路线保持、大小地图独立虚线参数、原生地图投影、失效位置/目标清除、PE结构与原适配门禁。
- 模拟器执行原始寻路和投影代码；内存/CRT/日志使用离线替身，最终GPU绘制被捕获而未显示。离线结果本身不代表游戏画面。用户现已确认当前运行正常；助手本轮未取得截图，不能称独立视觉检查通过。
- PID7580只读核对11个现用ASI，与当前包哈希一致；两个8字节地图槽归属旧版XunLu，与已记录其他Mod覆盖区间不重叠。本版沿用完全相同的游戏钩子。
- 本轮PID8968日志确认大小地图槽初始化、1712次虚线补接成功与1748次道路路线成功发布。用户明确“当前运行确认没有问题了，可以封装了”，验收仅限其本轮测试范围。检查时游戏已关闭，助手未取得画面或本轮内存/模块哈希，组合状态及其他加载顺序未补验。
- 已记录维护问题：同一三位小数位置约19分钟内1740次偏离路线重算。原机码含道路高度差达到4米时强制触发重算的分支，与本次现象吻合；尚未完成现场归因、CPU/帧率测量或修复。用户获告知后仍明确授权原样封装，不将此问题写为已解决。
- ZIP CRC、逐文件SHA、INI/ASI同名、侧车校验通过后，才删除旧寻路安装包及校验文件。旧源码、ASI/INI基准和诊断保留在build/reuse-0.1.0与research。

## 实现与维护

原件为用户提供的CrimsonRoute 8.0.1原生ASI，不是恢复出的完整源码。原道路搜索、校验和绘制仍来自原作者。新增源码仅负责道路起点重试及分段绘制适配，见[src/connector.cpp](src/connector.cpp)。作者身份/整Mod分发许可未随输入提供，保留原件和第三方声明，不冒称原实现为本项目原创。

0.1.1在原ASI追加独立代码、数据及合并的异常展开表；代码页不可写，没有新增导入、TLS或游戏钩子。只改ASI内三处寻路调用和两处主路线绘制调用；候选搜索保持原阻断和道路资格，最终道路段仍经过原130f50检查。绘制暂存并恢复原渲染线程的点列，补接使用原Dashed枚举2、1.25像素、6/4虚线长度/间隔，无描边；正常道路参数原样传递。

游戏槽保持：大地图566ff90→da8ff0、小地图5674520→e13d80，各8字节；未知占用继续拒绝。现有Mod初始化状态已只读保存；未知第三方叠加层及不同加载顺序的画面组合未覆盖。

游戏EXE SHA256：`a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a`。

本版ASI SHA256：`2315c6898da9a0d073284d6b23e0366c4ca2171c15cf45d7fb3fe6abab5fa5c8`。

本版正式ZIP SHA256：`c8da1bc5056ccb31bf60db6ba843735c1a18c908324c5aa2728e3327788405a1`。

正式验收及完整性证据：[用户验收](research/release-0.1.1/ACCEPTANCE.json)、[运行日志核查](research/release-0.1.1/LOG-REVIEW.json)、[正式交付](research/release-0.1.1/DELIVERY.json)、[逐字节校验](research/release-0.1.1/FINAL-INTEGRITY.json)。历史测试包SHA与旧证据保留，不回写历史报告。

证据：[新增回归](research/dashed-connector/CONNECTOR-TESTS.json)、[适配门禁](research/dashed-connector/VALIDATION.json)、[现用Mod](research/dashed-connector/live-before.json)、[交付与清理](research/dashed-connector/DELIVERY.json)、[补丁清单](build/reuse-0.1.1/patch-manifest.json)。首次删减和无路线调查保存在research/compat-2949与research/no-lines-0.1.0；旧交付文档在build/reuse-0.1.0/release-input。

开发测试构建顺序（历史流程，不用于覆盖正式版验收；任何二进制修改都须重新验收）：

```powershell
python "mods/寻路/tools/build_connector.py"
python "mods/寻路/tools/test_connector.py"
python "mods/寻路/tools/validate_xunlu.py" --connector
python "mods/寻路/tools/audit_live.py" --connector
python "mods/寻路/tools/prepare_connector_delivery.py"
python "tools/maintenance/repackage_pinyin.py" --test-mod 寻路
python "mods/寻路/tools/finalize_connector_delivery.py"
```

依赖：Python pefile；Capstone复用mods/存档装备齿轮添加/build/python-deps；Unicorn安装在本Mod build/python-deps；Zig复用mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe，编译缓存仅在寻路/build。只有audit_live需只读游戏进程权限，其余不访问真实游戏进程。调试日志内部可能仍显示CrimsonRoute/8.0.1，以哈希认定版本。
