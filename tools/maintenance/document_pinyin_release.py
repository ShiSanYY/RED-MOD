"""Record user acceptance and the current seven release entry points."""
from repackage_pinyin import ROOT, SPECS, CHINESE
import json

rule='''## 正式包命名长期规范（2026-09-12）

- 用户要求 Mod 对外名称使用中文名的拼音，每个字的拼音首字母大写，不使用英文译名。以下明确指定的名称优先于按旧中文目录名自行推导。
- 滑翔弓模型修复：`GongMoXingXiuFu`；火枪免装弹：`HuoQiangMianZhuangDan`；冥想：`MingXiang`；取消收武器警戒：`QuXiaoJingJieZhuangTai`；提灯按需隐藏：`TiDengYinCang`；体术勇气动作：`ShengJiDongHua`；无限生存：`ShengCunHeLengQue`。
- 正式安装包统一为 `<拼音名>-<版本>-<游戏构建号>-DMM.zip`，附同名 `.zip.sha256`，不再以旧英文产品名或 candidate/preview 作为正式包名称。
- 本次保留项目中文目录、内部 ASI/INI/日志名及运行代码，以兼容既有读取逻辑；对外拼音命名从本次交付起执行。以后新增名称同样遵守上述拼音规则。
- 当前统一重新封装入口：`tools/maintenance/repackage_pinyin.py`；各 Mod 的 `build/pinyin-release/INPUT.json` 和 `payload/` 保存对应基线及校验，`research/pinyin-release/` 保存交付及清理证据。以后改功能需先生成并验证新的基线、更新版本，再按此规则封装；不要直接运行历史封装脚本交付旧命名包。

'''
p=ROOT/'AGENTS.md';s=p.read_text('utf8')
if '## 正式包命名长期规范' not in s:s=s.replace('## 需求分析与实施方式',rule+'## 需求分析与实施方式')
accept='- 2026-09-12 用户确认冥想Mod与弓箭模型残留均已验证完毕，授权正式打包。最新速度与飘叶测试构建原样转正式 `MingXiang 1.4.0`，弓箭永久隐藏0.1.0运行构建原样转正式 `GongMoXingXiuFu 1.0.0`。本项覆盖此前相关“待游戏验收／保留1.3.5交付包”的状态；其他角色、陡坡和全部Mod组合等未明确验证范围不扩大认定。全部七个Mod按本次拼音规范重新封装，校验后清理旧安装包，保留源码和证据。\n\n'
if accept not in s:s=s.replace('## 长期记录\n\n','## 长期记录\n\n'+accept)
p.write_text(s,encoding='utf8')
rows=[]
for folder,name,version,source,evidence,effect,status in SPECS:
 m=ROOT/'mods'/folder;report=json.loads((m/'research/pinyin-release/DELIVERY.json').read_text('utf8'))
 old=m/'docs/历史说明-拼音正式封装前.md';old.parent.mkdir(exist_ok=True)
 if not old.exists():old.write_text((m/'README.md').read_text('utf8'),encoding='utf8')
 filename=PathName=report['package'].replace('\\','/').split('/')[-1]
 sourcepath={'冥想功能':'src/speed-effects-2850/；tools/build_speed_effect_update.py；build/speed-effects-2850/',
 '滑翔弓模型闪现修复':'src/；tools/build.ps1；build/candidate-0.1.0/',
 '提灯按需显示':'src/；tools/build.ps1；build/release-1.0.0/',
 '体术与勇气动作':'src/；tools/build.ps1；build/1.0.2/'}.get(folder,'src/game-2850/；build/update-2850/；research/update-2850/')
 text=f'''# {name}

当前正式包：**{version}**，适配游戏 **1.0.0.2850**。中文功能：{folder}。

[DMM安装包](dist/{filename}) · [SHA-256校验](dist/{filename}.sha256)

{effect}

## 验证状态

{status}

2026-09-12按用户指定拼音名称重新封装。ASI运行文件和INI配置与对应构建基线逐字节一致，ZIP完整性、逐项内容及SHA-256复核通过。本次未重新进行游戏测试。用户验收与本地封装验证分别记录，不把其他版本的验收扩大到未测试版本或场景。

## 安装与撤销

在DMM禁用旧版和同功能测试模块，导入上方ZIP，仅启用一份，按管理器流程挂载后重启游戏。撤销时禁用本Mod、重新挂载并重启；不要在运行中热卸载。

对外名称与ZIP使用指定拼音；内部ASI、INI和日志名称保留原样，配置读取方式不变。助手没有写入游戏源目录、修改手动存档或退出游戏。

## 维护与限制

当前功能源码与构建：`{sourcepath}`。原有角色、版本、场景与组合兼容限制继续适用，详细技术证据及历史限制见[封装前说明](docs/历史说明-拼音正式封装前.md)；其中旧包路径和待验收状态属于历史，以本页及最新验收记录为准。

统一封装入口：[repackage_pinyin.py](../../tools/maintenance/repackage_pinyin.py)，依赖项目内 `../冥想功能/.venv/Scripts/python.exe`。运行文件输入及哈希保存在 `build/pinyin-release/INPUT.json` 与 `payload/`；重新运行可复现本次包。功能更新应从上述源码重新构建并验证后，更新封装基线和版本，不用历史脚本发布旧命名包。

[交付与基线校验](research/pinyin-release/DELIVERY.json) · [旧安装包清理记录](research/pinyin-release/CLEANUP.json)

`dist/`仅保留本次ZIP及校验文件；源码快照、依赖、失败诊断和历史说明保留在维护目录。第三方依赖及许可沿用原构建记录，许可随原包保留。
'''
 (m/'README.md').write_text(text,encoding='utf8')
 if folder in ['冥想功能','滑翔弓模型闪现修复']:
  (m/'research/pinyin-release/ACCEPTANCE.json').write_text(json.dumps({'date':'2026-09-12','user_statement':'冥想mod和弓箭模型残留已经验证完毕，可以打包正式版','version':version,'basis':'user confirmation of latest candidate; exact binary preserved','asi_sha256':{k:v for k,v in report['entries'].items() if k.endswith('.asi')},'package_sha256':report['sha256'],'not_retested_by_assistant':True},ensure_ascii=False,indent=2),encoding='utf8')
 rows.append(f'| {name} | {version} | [安装包](mods/{folder}/dist/{filename}) |')
(ROOT/'README.md').write_text('''# 红色沙漠 Mod 项目

2026-09-12：七个Mod已按用户指定的拼音名称重新封装为正式包，适配游戏1.0.0.2850。冥想最新测试版及弓箭模型残留修复已获用户确认验收。

| Mod | 版本 | DMM ZIP |
| --- | --- | --- |
'''+ '\n'.join(rows)+'''

在DMM禁用旧版及同功能测试模块，导入对应ZIP，仅启用一份，正常挂载后重启。撤销：禁用、重新挂载并重启，不热卸载。

本次运行文件与配置保持对应基线不变，所有ZIP内容与SHA-256复核通过。升级动画1.0.2和提灯1.0.0未因本次重新封装增加游戏验收结论，详见各Mod README。

对外名称使用指定拼音；内部加载/配置/日志名保留以兼容既有逻辑。每个Mod的dist仅保留当前ZIP及校验；源码、构建、依赖与失败记录继续保留。旧安装包已在新版全部校验通过后清理。

长期规范：[AGENTS.md](AGENTS.md)。统一封装：[repackage_pinyin.py](tools/maintenance/repackage_pinyin.py)。汇总校验：[交付记录](tools/maintenance/pinyin-release-2026-09-12.json)。各Mod research/pinyin-release保存本次验收、交付和清理记录。

游戏源目录严格只读，本次未部署、未修改游戏或手动存档、未主动退出游戏。
''',encoding='utf8')
for relative in ['mods/冥想功能/research/speed-effects-2850/README.md','mods/冥想功能/docs/冥想速度与飘叶测试版.md']:
 p=ROOT/relative;s=p.read_text('utf8')
 banner='> 2026-09-12最新状态：用户已确认验证完毕，同一运行文件已转正式 MingXiang 1.4.0，见冥想Mod当前README及research/pinyin-release/ACCEPTANCE.json。旧测试ZIP已在正式包校验后清理；下文保留开发时的证据、假设及历史待验收状态，不代表当前发布状态。\n\n'
 if not s.startswith(banner):p.write_text(banner+s,encoding='utf8')
# User clarification: Chinese archive names, Pinyin ASI basenames.
p=ROOT/'AGENTS.md';s=p.read_text('utf8')
start=s.index('## 正式包命名长期规范');end=s.index('## 需求分析与实施方式',start)
s=s[:start]+'''## 正式包命名长期规范（2026-09-12，用户澄清）

- ZIP压缩包名称使用中文；包内ASI文件使用中文名的拼音，每个字的拼音首字母大写，不使用英文译名。此规则覆盖此前将ZIP命名为拼音、保留英文ASI名的错误解释。
- 中文包名与ASI名对应：滑翔弓模型修复 → `GongMoXingXiuFu.asi`；火枪免装弹 → `HuoQiangMianZhuangDan.asi`；冥想 → `MingXiang.asi`；取消收武器警戒 → `QuXiaoJingJieZhuangTai.asi`；提灯按需隐藏 → `TiDengYinCang.asi`；体术勇气动作 → `ShengJiDongHua.asi`；无限生存 → `ShengCunHeLengQue.asi`。
- 安装包统一为 `<中文名>-<版本>-<游戏构建号>-DMM.zip`，附同名UTF-8编码`.zip.sha256`。正式包不使用candidate/preview。
- 本次ASI只改文件名，二进制内容不变。INI读取使用代码中固定名称，配置文件及日志名保持原样；项目中文目录保持原路径。
- 当前统一封装入口为 `tools/maintenance/repackage_pinyin.py`；各Mod `build/pinyin-release/` 保存输入基线，`research/pinyin-release/` 保存验收、交付与清理记录。未来功能更新先构建、验证新基线并更新版本，再按本规范封装；历史封装脚本不作为当前交付入口。

'''+s[end:]
s=s.replace('全部七个Mod按本次拼音规范重新封装','全部七个Mod按中文ZIP、拼音ASI规范重新封装')
p.write_text(s,encoding='utf8')
for folder,name,*_ in SPECS:
 p=ROOT/'mods'/folder/'README.md';s=p.read_text('utf8')
 s=s.replace('# '+name+'\n','# '+CHINESE[name]+'\n')
 s=s.replace('按用户指定拼音名称重新封装','按用户指定的中文ZIP、拼音ASI规则重新封装')
 s=s.replace('对外名称与ZIP使用指定拼音；内部ASI、INI和日志名称保留原样，配置读取方式不变。',f'ZIP使用中文名称，包内ASI为 `{name}.asi`；INI与日志名称保留原样。已检查配置读取：使用模块所在目录加固定INI名称，改ASI文件名不改变配置路径。')
 p.write_text(s,encoding='utf8')
p=ROOT/'README.md';s=p.read_text('utf8').replace('按用户指定的拼音名称','按用户指定的中文ZIP、拼音ASI规则')
s=s.replace('对外名称使用指定拼音；内部加载/配置/日志名保留以兼容既有逻辑。','ZIP压缩包使用中文名，包内ASI使用指定拼音名；INI和日志名保持原样以兼容读取逻辑。')
for name,chinese in CHINESE.items():s=s.replace('| '+name+' |','| '+chinese+' |')
p.write_text(s,encoding='utf8')
print('Documentation and acceptance updated: Chinese ZIP / Pinyin ASI.')
