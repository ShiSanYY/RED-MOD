"""Prepare one DMM archive with directly included resource and ASI components."""
import ctypes,time
from build_resource_mod import ROOT,load,sha,json_bytes
VERSION='0.6.2'
def main():
 resource=ROOT/'build/visione-runtime-0.6.2/resources';record=load(resource/'BUILD.json')
 data={n:(resource/n).read_bytes() for n in record['entries']};assert all(sha(b)==record['entries'][n] for n,b in data.items())
 asi=ROOT/'build/visione-runtime-0.6.2/BiJiAoNeiTiHuan.asi';dll=ctypes.WinDLL(str(asi))
 for _ in range(50):
  if dll.BiJiAoNeiTiHuanStatus():break
  time.sleep(.1)
 assert dll.BiJiAoNeiTiHuanStatus()==3
 entries={'Resources/'+n:b for n,b in data.items()}
 entries['BiJiAoNeiTiHuan.asi']=asi.read_bytes()
 entries['安装说明.txt']=INSTRUCTIONS.encode('utf-8-sig')
 out=ROOT/'build/visione-bundle-0.6.2';out.mkdir(exist_ok=True)
 for name,b in entries.items():
  dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
 report=dict(name='比吉奥内模型替换',version=VERSION,kind='unified_runtime_root_asi',game_files_written=False,status='local_structure_checks_passed_game_acceptance_pending',entries={p:sha(b) for p,b in entries.items()},resource_count=49,host_rejection_passed=True,binary_version=VERSION,layout='root_asi_with_resource_subfolder',dmm_import_tested=False,game_tested=False)
 (out/'BUILD.json').write_bytes(json_bytes(report));print('Single DMM archive baseline: 49 resources + ASI; no nested ZIPs; live DMM import pending')
INSTRUCTIONS=r"""比吉奥内模型替换 0.6.2（游戏构建2850，记忆演出诊断版）

当前物品采样确认比吉奥内为2271/0354，欺诈者的费多拉为5747/0451。此版删除误加的0451私有预制体与图标，只保留39组比吉奥内装配映射。克里夫、德米安、翁卡装配时替换，NPC和未知身份保持原版。外观引用游戏已有的霜降诅咒头盔模型路径，暂不锁定此前捕获的染色和材质。记忆演出中手持头盔尚未修复，本版仅增加不改动游戏行为的限量日志探针，用来确定其加载入口。

只有一个安装ZIP，不要解压后分别导入，不要寻找第二个安装包。
1. 先退出游戏；在DMM禁用并移除旧版比吉奥内资源及ASI，避免同资源重复挂载和同名ASI占用。
2. 将“比吉奥内模型替换-0.6.2-2850-DMM.zip”整包导入DMM一次。若报文件占用，请先停止导入并查明占用进程，不要反复覆盖。
3. 启用包内资源，并在ASI页确认BiJiAoNeiTiHuan已列出且启用。两个组件均必需；没有INI。
4. 重新挂载并启动游戏，先确认欺诈者的费多拉恢复原版，然后识别或重播一次记忆。不要把演出仍显示旧头盔视为本版的最终修复结果；该测试用于收集入口日志。

包内根目录BiJiAoNeiTiHuan.asi是角色校验插件，Resources是资源组件；没有Plugin子目录、dmm_pack.json或内层ZIP。39份私有目标预制体和9个图标对应原0354系列；没有0451私有资源。只读内存采样显示记忆演出中人物佩戴阶段已进入替换钩子，手持阶段可能使用另一入口，具体仍待探针日志验证。ASI页出现文件不等于已启用；保留DMM日志供排查。

身份校验使用三位主角装配节点的精确appearance白名单，不使用易变实例编号。未知演出对象不全局替换；NPC学者手持演出头盔保持原版。主角使用演出是目标范围，具体覆盖和贴合仍待实测。
运行日志：E:\RED MOD\mods\比吉奥内模型替换\research\actor-runtime\runtime.log。
本地检查不等于模型、染色或卸下逻辑已在游戏验证。助手未部署游戏目录。
撤销：在DMM禁用本包资源及BiJiAoNeiTiHuan插件，重新挂载并重启游戏。
"""
if __name__=='__main__':main()
