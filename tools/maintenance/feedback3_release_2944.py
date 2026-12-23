"""Campfire ordinal and visual-only lantern correction, no deployment."""
from repair_2944 import ROOT, OUT, sha, save, main as package
import json, re, zipfile

SPECS=[
 ('冥想功能','冥想','MingXiang','1.7.19','1.7.20','将篝火资源序号12793更新为当前2944原版表的12828，路径和资源键0xf4f2d对应原有campfire_05。旧序号现为水闸，因此保留严格序号检查并更新正确值，未放宽对象限制。新增构造、资源初始化、序号和原生验证失败日志。用户已确认1.7.19武器摆放与加速恢复；本版篝火生成、交互与清理仍待游戏验收。'),
 ('提灯按需显示','提灯按需隐藏','TiDengYinCang','1.0.4','1.0.5','腰间隐藏模型及fire2火苗视觉特效，举起恢复原启用状态；保留fire1灯光发射器和spot1原版聚光灯，不改亮暗阈值。原版照明仍随环境切换。亮暗两处采样与原生特效资产表明fire1含灯光、fire2为视觉发射器；只选择fire2的回归及1000次切换通过。实际火苗消失和照明完整保留仍待游戏验收。')]

def main():
 table=ROOT/'mods/冥想功能/research/feedback3-2944/TABLE-ORDINAL-CHECK.json'
 rows=json.loads(table.read_text('utf8'));assert rows[1]['ordinal']==12828 and rows[1]['names'][0]=='gimmick_craft_cook_campfire_05'
 for folder,*_ in SPECS:(ROOT/'mods'/folder/'research/feedback3-2944').mkdir(exist_ok=True)
 package(SPECS,'feedback3-2944','FEEDBACK3-DELIVERY.json')
 index=ROOT/'2944版本安装清单.md';text=index.read_text('utf8')
 for folder,title,stem,old,version,detail in SPECS:
  text='\n'.join(line.replace(old,version) if f'| {title} |' in line else line for line in text.split('\n'))
  mod=ROOT/'mods'/folder;p=mod/'README.md';body=p.read_text('utf8')
  block=f'<!-- UPDATE-2944 -->\n当前交付：**游戏1.0.0.2944 / Mod {version}**。[当前安装包](dist/{title}-{version}-2944-DMM.zip)。\n\n{detail}\n\n本地回归、包完整性和钩子检查通过，新增效果待游戏验收。见[本轮记录](research/feedback3-2944/README.md)。下方为历史资料。\n<!-- /UPDATE-2944 -->'
  body,n=re.subn(r'<!-- UPDATE-2944 -->.*?<!-- /UPDATE-2944 -->',lambda m:block,body,count=1,flags=re.S);assert n==1;p.write_text(body,encoding='utf8')
  (mod/'research/feedback3-2944/README.md').write_text(f'# {title} {version}\n\n{detail}\n\n用户PID24548：冥想1.7.19初始化0，环境三路与天气scaled递增/refused=0，NPC1→15；用户明确武器已恢复、加速正常。篝火日志已到native_context_create_begin但prepare_failed=ffffffff；当前表序号变更见TABLE-ORDINAL-CHECK.json（冥想目录）。提灯暗处及亮处数据见项目research/update-2944/feedback-2/LANTERN-DARK-runtime.json和LANTERN-BRIGHT-runtime.json；用户确认1.0.4明暗照明正常、火苗仍可见。\n\n本轮保留原生创建、所有权、保存排除与清理保护；钩子位置和类型不变，122字节保护、50入口无项目内重叠。冥想完整回归含火枪双顺序，提灯10000模型与1000特效切换、原关状态/异常对象/失败恢复测试通过。未知第三方及新增游戏内组合未验收。\n\n源码src/game-2944；构建build/game-2944；前版基线build/baseline-{old}；交付/源码/清理凭据见本目录JSON。INI与游戏资源不变。\n\n安装：游戏关闭时在DMM停用旧版、导入新ZIP，同功能只启用一份。撤销：DMM禁用、重新挂载并重启，不热卸载。未自动部署、写游戏源目录/进程/存档或启动退出游戏。\n',encoding='utf8')
 text=text.split('\n2026-09-19本轮更新：')[0]+'\n当前补修：冥想1.7.20修正篝火资源编号；提灯1.0.5仅隐藏fire2视觉、保留fire1/spot1照明。马上0.2.18不变。用户已确认冥想武器摆放及加速恢复；新篝火和提灯效果待验收。\n';index.write_text(text,encoding='utf8')
 final=OUT/'FINAL-INTEGRITY.json';(OUT/'BEFORE-FEEDBACK3-INTEGRITY.json').write_bytes(final.read_bytes());records=[]
 for p in sorted((ROOT/'mods').glob('*/dist/*-2944-DMM.zip')):
  digest=sha(p.read_bytes());assert p.with_suffix('.zip.sha256').read_text('utf8').split()[0]==digest
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None
   for n in z.namelist():
    if n.endswith('.ini'):assert n[:-4]+'.asi' in z.namelist()
   records.append({'package':str(p.relative_to(ROOT)),'sha256':digest,'entries':len(z.namelist()),'integrity':True})
 assert len(records)==11;save(final,records)
 p=ROOT/'AGENTS.md';p.write_text(p.read_text('utf8')+'\n- 2026-09-19 PID24548验证：用户确认冥想武器与加速恢复，初始化0，三路环境/天气及NPC日志支持；篝火prepare失败，当前原表同资源键0xf4f2d序号12793→12828，旧号现为水闸。冥想1.7.20更新严格序号并加失败阶段日志；提灯1.0.5仅隐藏fire2视觉，保留fire1灯光发射器与spot1，用户已确认1.0.4照明正常。122保护/50入口、完整本地回归、11包校验通过，旧二包验后清理并保留基线。新篝火/灯光视觉待验收；马上0.2.18不变。未部署/写游戏源文件进程存档/启动退出。见research/update-2944/FEEDBACK3-DELIVERY.json。\n',encoding='utf8')
 print('Two updates packaged; all 11 current packages verified; new gameplay pending.')
