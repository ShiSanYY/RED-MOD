"""Refresh current delivery documentation and verify every current package."""
from repair_2944 import SPECS, ROOT, OUT, sha, save
import json, re, zipfile

index=ROOT/'2944版本安装清单.md'
text=index.read_text('utf8')
for folder,title,stem,old,version,detail in SPECS:
 text='\n'.join(line.replace(old,version) if f'| {title} |' in line else line for line in text.split('\n'))
 mod=ROOT/'mods'/folder
 readme=mod/'README.md'; body=readme.read_text('utf8')
 block=f'''<!-- UPDATE-2944 -->
当前交付：**游戏1.0.0.2944 / Mod {version}**。[当前安装包](dist/{title}-{version}-2944-DMM.zip)。

{detail}

本地构建、回归和封装校验通过；**新版游戏效果及实际组合待验收**。详见[修复记录](research/fixes-2944/README.md)。下方旧版本内容仅为历史维护记录，旧包已清理。
<!-- /UPDATE-2944 -->'''
 body=re.sub(r'<!-- UPDATE-2944 -->.*?<!-- /UPDATE-2944 -->',lambda m:block,body,count=1,flags=re.S)
 readme.write_text(body,encoding='utf8')
 evidence=mod/'research/fixes-2944'
 (evidence/'README.md').write_text(f'''# {title} {version} 修复记录

适配游戏1.0.0.2944。前版{old}；用户报告故障后在项目内修复，未自动部署。

{detail}

当前源码：`../../src/game-2944/`；编译与回归日志：`../../build/game-2944/`；旧源码和包内文件：`../../build/baseline-{old}/`。
`DELIVERY.json`记录交付哈希，`SOURCE-HASHES.json`记录源码，`CLEANUP.json`记录新包验证后删除的旧安装包。INI和游戏资源内容沿用前版。

共同校验：119项静态字节保护、50处代码入口无项目内重叠；冥想/火枪及马上成对钩子本地加载顺序回归通过。当前入口清单见项目`research/update-2944/HOOK-RANGES.json`。第三方完整钩子和游戏内组合尚未覆盖。

现场证据：项目`research/update-2944/FAILURES-LIVE.json`保留旧版已加载模块和状态；新包未进入该次进程。取消警戒入口从0x242d62b移至0x242d310（InlineHook，启动保护10字节，重叠审计保守16字节）；其他三个Mod沿用当前2944钩子。未知改写继续拒绝。

安装与撤销：关闭游戏后在DMM停用旧版、导入当前ZIP，每个功能仅启用一份；带Resources的包一并挂载，然后启动。撤销时禁用、重新挂载并重启，不热卸载。实际游戏效果仍待用户验收，不把编译或夹具通过视为游戏通过。
''',encoding='utf8')
text=text.replace('在DMM停用原2850版本及同功能测试模块','在DMM停用被替换的旧版本及同功能测试模块')
text+='\n本轮四项故障修复：冥想1.7.17、马上武器安放0.2.17、取消收武器警戒1.0.4、提灯按需隐藏1.0.3。仅需更新这四包；其它包未变。马匹固定骨骼基准的多次上马效果、提灯火苗名称链及视觉效果、冥想启动与取消警戒仍需游戏验收。\n'
index.write_text(text,encoding='utf8')
final=OUT/'FINAL-INTEGRITY.json'
archive=OUT/'INITIAL-DELIVERY-INTEGRITY.json'
if not archive.exists():archive.write_bytes(final.read_bytes())
rows=[]
for p in sorted((ROOT/'mods').glob('*/dist/*-2944-DMM.zip')):
 digest=sha(p.read_bytes());assert p.with_suffix('.zip.sha256').read_text('utf8').split()[0]==digest
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  names=z.namelist()
  for n in names:
   if n.endswith('.ini'):assert n[:-4]+'.asi' in names
  rows.append({'package':str(p.relative_to(ROOT)),'sha256':digest,'entries':len(names),'integrity':True})
assert len(rows)==11
save(final,rows)
agents=ROOT/'AGENTS.md'
note='\n- 2026-09-18 四项2944故障修复：冥想1.7.17修正.inl遗漏旧调用字节保护；马上0.2.17以正常现场固定骨骼基准，取消首次帧校准；取消警戒1.0.4移至242d310完整求值入口覆盖缓存返回，保留原版共享缓存；提灯1.0.3通过原生组件开关隐藏自身fire1/fire2并恢复。119保护/50入口无重叠、本地回归及11包完整性通过，旧四包验后清理，基线保留。新版游戏功能/多马型及提灯名称链和视觉待验收，不宣称已实机修复。未部署/写游戏进程或源目录/存档/启动退出游戏。见各Mod research/fixes-2944及research/update-2944/FIXES-DELIVERY.json。\n'
body=agents.read_text('utf8')
if note.strip() not in body:agents.write_text(body+note,encoding='utf8')
print('Updated four READMEs, evidence, installation index and AGENTS; all 11 packages verified.')
