"""Prepare one DMM archive with directly included resource and ASI components."""
import ctypes,time
from build_resource_mod import ROOT,load,sha,json_bytes
VERSION='0.6.0'
def main():
 resource=ROOT/'build/visione-runtime-0.6.0/resources';record=load(resource/'BUILD.json')
 data={n:(resource/n).read_bytes() for n in record['entries']};assert all(sha(b)==record['entries'][n] for n,b in data.items())
 asi=ROOT/'build/visione-runtime-0.6.0/BiJiAoNeiTiHuan.asi';dll=ctypes.WinDLL(str(asi))
 for _ in range(50):
  if dll.BiJiAoNeiTiHuanStatus():break
  time.sleep(.1)
 assert dll.BiJiAoNeiTiHuanStatus()==3
 entries={'Resources/'+n:b for n,b in data.items()}
 entries['BiJiAoNeiTiHuan.asi']=asi.read_bytes()
 entries['安装说明.txt']=INSTRUCTIONS.encode('utf-8-sig')
 out=ROOT/'build/visione-bundle-0.6.0';out.mkdir(exist_ok=True)
 for name,b in entries.items():
  dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
 report=dict(name='比吉奥内模型替换',version=VERSION,kind='unified_runtime_root_asi',game_files_written=False,status='local_structure_checks_passed_game_acceptance_pending',entries={p:sha(b) for p,b in entries.items()},resource_count=55,host_rejection_passed=True,binary_version=VERSION,layout='root_asi_with_resource_subfolder',dmm_import_tested=False,game_tested=False)
 (out/'BUILD.json').write_bytes(json_bytes(report));print('Single DMM archive baseline: 55 resources + ASI; no nested ZIPs; live DMM import pending')
INSTRUCTIONS=r"""比吉奥内模型替换 0.6.0（游戏构建2850，待游戏验收）

固定使用此前捕获的霜降诅咒头盔（Frostcursed Plate Helm）模型、染色和材质。克里夫、德米安、翁卡装配已映射的比吉奥内头盔时替换；NPC和未知身份保持原版。共用背包图标仍替换，名称、说明、属性和原动作保持。本Mod不改变游戏原本的装备资格或角色解锁条件。

只有一个安装ZIP，不要解压后分别导入，不要寻找第二个安装包。
1. 先退出游戏；在DMM禁用并移除旧版比吉奥内资源及ASI，避免同资源重复挂载和同名ASI占用。
2. 将“比吉奥内模型替换-0.6.0-2850-DMM.zip”整包导入DMM一次。若报文件占用，请先停止导入并查明占用进程，不要反复覆盖。
3. 启用包内资源，并在ASI页确认BiJiAoNeiTiHuan已列出且启用。两个组件均必需；没有INI。
4. 重新挂载并启动游戏，验证读档、克里夫佩戴/卸下、角色切换、NPC及比吉奥内使用演出。

包内根目录BiJiAoNeiTiHuan.asi是角色校验插件，Resources是资源组件；没有Plugin子目录、dmm_pack.json或内层ZIP。0.6.0沿用0.5.0的40组映射和55项资源，包括实际比吉奥内物品Card_Vision_Helm所用0451预制体及图标，只把角色放行范围扩至三位可操控主角。其他角色能否装备该剧情头盔、装配时的资源分支和贴合仍须游戏内分别验证。DMM导入和游戏效果仍待验证。ASI页出现文件不等于已启用；保留DMM日志供排查。

身份校验使用三位主角装配节点的精确appearance白名单，不使用易变实例编号。未知演出对象不全局替换；NPC学者手持演出头盔保持原版。主角使用演出是目标范围，具体覆盖和贴合仍待实测。
运行日志：E:\RED MOD\mods\比吉奥内模型替换\research\actor-runtime\runtime.log。
本地检查不等于模型、染色或卸下逻辑已在游戏验证。助手未部署游戏目录。
撤销：在DMM禁用本包资源及BiJiAoNeiTiHuan插件，重新挂载并重启游戏。
"""
if __name__=='__main__':main()
