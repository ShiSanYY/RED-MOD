"""Release the diagnosed fixed-length startup-guard correction."""
from repair_2944 import ROOT, OUT, sha, save, main as package
import json, zipfile

def main():
 detail='修正1.7.18新增三处字节保护长度错误：原校验函数固定接受32字节，本次提供完整32字节原生指令序列，未移除保护。构建新增校验长度门禁，完整本地回归通过。1.7.18在PID24108的天气初始化返回7，未进入正常功能循环；1.7.19启动和功能仍待重新加载验收。保留上一版武器、篝火上下文及环境对象修正，NPC视觉与提灯完整需求仍未确认。'
 mod=ROOT/'mods/冥想功能';evidence=mod/'research/feedback2-init-2944';evidence.mkdir(exist_ok=True)
 package([('冥想功能','冥想','MingXiang','1.7.18','1.7.19',detail)],'feedback2-init-2944','FEEDBACK2-INIT-DELIVERY.json')
 p=mod/'README.md';text=p.read_text('utf8');text=text.replace('Mod 1.7.18','Mod 1.7.19').replace('冥想-1.7.18-2944-DMM.zip','冥想-1.7.19-2944-DMM.zip');text=text.replace('<!-- /UPDATE-2944 -->',detail+'\n\n<!-- /UPDATE-2944 -->',1);p.write_text(text,encoding='utf8')
 (evidence/'README.md').write_text('# 冥想1.7.19启动修正\n\n'+detail+'\n\n证据：项目research/update-2944/feedback-2/WEATHER-GUARDS-24108.json，以及PID24108初始化只读采样。前三处新增保护现为32字节，121项保护及50入口无重叠。未新增或移动钩子；冥想/火枪双顺序与所有原回归通过。旧源码和二进制保留build/baseline-1.7.18，旧包校验后清理，INI/资源不变。未部署、写游戏源目录/进程/存档，未启动或退出游戏。\n\n安装：在游戏关闭时用DMM停用旧冥想，导入1.7.19后重启；其他包不需更新。撤销：DMM禁用并重新挂载重启，不热卸载。\n',encoding='utf8')
 p=ROOT/'2944版本安装清单.md';p.write_text(p.read_text('utf8').replace('1.7.18','1.7.19')+'\n冥想1.7.19另修正新增保护的长度错误；上一版1.7.18实机初始化失败，不作为有效功能验收。\n',encoding='utf8')
 final=OUT/'FINAL-INTEGRITY.json';(OUT/'BEFORE-FEEDBACK2-INIT-INTEGRITY.json').write_bytes(final.read_bytes());rows=[]
 for p in sorted((ROOT/'mods').glob('*/dist/*-2944-DMM.zip')):
  digest=sha(p.read_bytes());assert p.with_suffix('.zip.sha256').read_text('utf8').split()[0]==digest
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None
   for n in z.namelist():
    if n.endswith('.ini'):assert n[:-4]+'.asi' in z.namelist()
   rows.append({'package':str(p.relative_to(ROOT)),'sha256':digest,'entries':len(z.namelist()),'integrity':True})
 assert len(rows)==11;save(final,rows)
 p=ROOT/'AGENTS.md';p.write_text(p.read_text('utf8')+'\n- 2026-09-19 PID24108新版只读核对：三ASI哈希匹配，提灯正常，环境engine+60/vtable正确；冥想1.7.18因新增短字节保护不满足code()固定32字节而初始化返回7。1.7.19补全三处32字节保护并新增构建长度门禁，完整回归、121保护/50入口、11包校验通过，旧包验后清理，未放松保护。待用户DMM更新重启验收。未写游戏进程源目录存档或启停游戏。见冥想research/feedback2-init-2944。\n',encoding='utf8')
 print('Meditation 1.7.19 packaged; all 11 current packages verified.')
