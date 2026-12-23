# 研发参考与依赖

以下源码仓库位于 `research/third_party/`。确切 URL 和 commit 记录在 `research/source_revisions.json`，保留各仓库原有许可证。

| 来源 | 本项目使用范围 |
|---|---|
| [lazorr410/crimson-desert-unpacker](https://github.com/lazorr410/crimson-desert-unpacker) | MIT；资源提取工具使用其 `paz_crypto.py` 的解密、LZ4 解码函数。未运行重打包器。其原 Python 索引解析器忽略目录记录，本项目已替换为自己的严格只读解析器。 |
| [Ekey/CD.PAZ.Tool](https://github.com/Ekey/CD.PAZ.Tool) | 读取归档格式实现作交叉参考，没有复制其 C# 实现到 Mod。未运行解包程序。 |
| [tkhquang/CrimsonDesertTools](https://github.com/tkhquang/CrimsonDesertTools) | MIT；参考战斗函数研究及短字节模式作静态扫描。未复制运行时插件。 |
| [wealdly/JustSkip](https://github.com/wealdly/JustSkip) | GPL-3.0-or-later；只审阅加速实现，无源码移植或链接。如以后采用代码，必须保留并遵循其许可。 |
| [faisalkindi/CDGuardCancel](https://github.com/faisalkindi/CDGuardCancel) | 审阅动画研究，在项目副本上运行只读 PAAC 分析器，输出报告。未执行其部署、还原或内存写入脚本。未将其代码编入本项目控制器。 |
| [shin2344234/master-looter](https://github.com/shin2344234/master-looter) | 审阅作者的 DMM 安装说明及 ZIP 文件布局，未构建或部署其插件。 |
| [sreerajjayaraj/player-status-modifier](https://github.com/sreerajjayaraj/player-status-modifier) | 审阅 DMM 的 INI 安装说明及玩家／伤害字节特征，在 EXE 副本中静态交叉核对；未移植或运行其伤害修改逻辑。 |

Python 与 Zig 依赖版本见 `requirements-dev.txt`，安装在本 Mod 的 `.venv` 内，未修改系统 Python。Zig 仅用于编译离线 C++ 测试程序，编译缓存放在本 Mod 的 `build` 目录。

提取的游戏资源和 EXE 副本仅用于本机研究，不是可分发的 Mod 包，不应随源码公开或打包上传。
