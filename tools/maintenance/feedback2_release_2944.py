"""Second feedback release; known partial results remain explicit."""
from repair_2944 import ROOT, OUT, sha, save, main as package
import json, re, zipfile

SPECS=[
 ('冥想功能','冥想','MingXiang','1.7.17','1.7.18','修正武器显示状态读取（render+1b8）、篝火上下文（transform+500/+540）和环境对象（engine+60），保留原生类型、所有权及字节保护。F10/F11、环境8倍、天气与火枪双加载顺序等离线回归通过。NPC日志曾记录1→15倍，但用户反馈的NPC视觉问题尚未定因；本次未宣称修复NPC。游戏内武器、篝火、环境和NPC效果均待验收。'),
 ('马上武器安放','马上武器安放','MaShangWuQiAnFang','0.2.17','0.2.18','将固定骨骼参考恢复为最后0.2.15调校所用的PID27560参考，原INI的位置和角度完全保留。不同首次姿态、对象重建及双加载顺序回归通过。游戏内外观及多次上下马待验收。'),
 ('提灯按需显示','提灯按需隐藏','TiDengYinCang','1.0.3','1.0.4','部分修复：撤回1.0.3整体关闭fire1/fire2的处理，因为fire1自身包含原版照明。腰部继续隐藏提灯模型，举起恢复；原版火苗和照明继续由游戏控制。亮处火苗仍可能可见，本版尚未完成“亮处不显示火苗、暗处保留原版照明”的完整需求，待只读场景采样确认。')]

def main():
 checks=json.loads((OUT/'feedback-2/OFFLINE-CHECKS.json').read_text('utf8'))
 assert checks['native_layout_checks'] and 'environment_root_cause' in checks
 package(SPECS,'feedback2-2944','FEEDBACK2-DELIVERY.json')
 index=ROOT/'2944版本安装清单.md';text=index.read_text('utf8')
 count=len(json.loads((OUT/'GUARD-CHECKS.json').read_text('utf8'))['checks'])
 for folder,title,stem,old,version,detail in SPECS:
  text='\n'.join(line.replace(old,version) if f'| {title} |' in line else line for line in text.split('\n'))
  mod=ROOT/'mods'/folder;readme=mod/'README.md';body=readme.read_text('utf8')
  block=f'<!-- UPDATE-2944 -->\n当前交付：**游戏1.0.0.2944 / Mod {version}**。[当前安装包](dist/{title}-{version}-2944-DMM.zip)。\n\n{detail}\n\n本地构建和封装校验通过；新版未完成游戏验收。见[本轮记录](research/feedback2-2944/README.md)。下方内容为历史记录。\n<!-- /UPDATE-2944 -->'
  body,n=re.subn(r'<!-- UPDATE-2944 -->.*?<!-- /UPDATE-2944 -->',lambda m:block,body,count=1,flags=re.S);assert n==1
  readme.write_text(body,encoding='utf8')
  (mod/'research/feedback2-2944/README.md').write_text(f'# {title} {version}\n\n2026-09-19，游戏1.0.0.2944，前版{old}。\n\n{detail}\n\n源码src/game-2944，编译及回归build/game-2944，前版源码/二进制/包内文件build/baseline-{old}。DELIVERY.json、SOURCE-HASHES.json、CLEANUP.json分别记录本轮交付、源码及验后清理。INI与游戏资源字节未改。\n\n共同静态检查{count}项字节保护、50处代码钩子无项目内重叠；冥想/火枪及马上钩子加载顺序回归通过。钩子位置和类型见项目research/update-2944/HOOK-RANGES.json，本轮未新增或移动钩子。未知第三方及本轮游戏组合未覆盖。\n\n原生字段依据和最后马匹参考检查见项目research/update-2944/feedback-2/OFFLINE-CHECKS.json。NPC日志回调不等同于视觉生效，提灯完整需求仍未完成。\n\n安装：游戏关闭时在DMM停用旧版、导入当前ZIP，每个功能一份，马上包的Resources一并挂载，然后启动。撤销：DMM禁用、重新挂载并重启，不热卸载。助手未部署、未写游戏源目录/进程/存档，未启动或退出游戏。\n',encoding='utf8')
 text=re.sub(r'\n本轮四项故障修复：.*', '', text)
 text+='\n2026-09-19本轮更新：冥想1.7.18、马上武器安放0.2.18、提灯按需隐藏1.0.4，其余八包不变。冥想武器/篝火/环境字段及马匹参考已离线修正，游戏效果待验收；NPC视觉问题尚未定因。提灯仅撤回影响照明的整组件关闭，亮处火苗隐藏尚未完成。\n'
 index.write_text(text,encoding='utf8')
 final=OUT/'FINAL-INTEGRITY.json';(OUT/'BEFORE-FEEDBACK2-INTEGRITY.json').write_bytes(final.read_bytes())
 rows=[]
 for p in sorted((ROOT/'mods').glob('*/dist/*-2944-DMM.zip')):
  digest=sha(p.read_bytes());assert p.with_suffix('.zip.sha256').read_text('utf8').split()[0]==digest
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None
   for n in z.namelist():
    if n.endswith('.ini'):assert n[:-4]+'.asi' in z.namelist()
   rows.append({'package':str(p.relative_to(ROOT)),'sha256':digest,'entries':len(z.namelist()),'integrity':True})
 assert len(rows)==11;save(final,rows)
 p=ROOT/'AGENTS.md';body=p.read_text('utf8');note='\n- 2026-09-19 二轮2944反馈：冥想1.7.18修正render+1b8、篝火transform+500/+540、environment engine+60并补主动加速失败诊断；马上0.2.18恢复最终0.2.15/PID27560骨骼参考，INI不变；提灯1.0.4仅撤回整fire1/fire2关闭，保留原版照明，亮处隐藏火苗未完成。NPC视觉问题未定因。121字节保护/50入口及本地回归、11包完整性通过；三旧包验后清理，基线与证据保留。用户现可进入游戏，待安装本轮三包后只读核对及实际验收，不能将离线通过写为实测。未部署/写游戏源目录进程存档/启动退出。见research/update-2944/FEEDBACK2-DELIVERY.json及各Mod research/feedback2-2944。\n'
 if note.strip() not in body:p.write_text(body+note,encoding='utf8')
 print('All 11 packages verified; documentation explicitly records two unresolved requirements.')

if __name__=='__main__':main()
