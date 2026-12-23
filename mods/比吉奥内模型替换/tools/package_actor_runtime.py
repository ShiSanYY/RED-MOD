"""Prepare one DMM archive with directly included resource and ASI components."""
import ctypes,time
from build_resource_mod import ROOT,load,sha,json_bytes
VERSION='0.3.1'
def main():
 resource=ROOT/'build/actor-runtime/resources';record=load(resource/'BUILD.json')
 data={n:(resource/n).read_bytes() for n in record['entries']};assert all(sha(b)==record['entries'][n] for n,b in data.items())
 asi=ROOT/'build/actor-runtime/BiJiAoNeiTiHuan.asi';dll=ctypes.WinDLL(str(asi))
 for _ in range(50):
  if dll.BiJiAoNeiTiHuanStatus():break
  time.sleep(.1)
 assert dll.BiJiAoNeiTiHuanStatus()==3
 entries={'Resources/'+n:b for n,b in data.items()}
 entries['BiJiAoNeiTiHuan.asi']=asi.read_bytes()
 entries['安装说明.txt']=INSTRUCTIONS.encode('utf-8-sig')
 out=ROOT/'build/unified-runtime-0.3.1';out.mkdir(exist_ok=True)
 for name,b in entries.items():
  dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
 report=dict(name='比吉奥内模型替换',version=VERSION,kind='unified_runtime_root_asi',game_files_written=False,status='local_structure_checks_passed_game_acceptance_pending',entries={p:sha(b) for p,b in entries.items()},host_rejection_passed=True,binary_version='0.3.0',layout='root_asi_with_resource_subfolder',dmm_import_tested=False,game_tested=False)
 (out/'BUILD.json').write_bytes(json_bytes(report));print('Single DMM archive baseline: 53 resources + ASI; no nested ZIPs; live DMM import pending')
INSTRUCTIONS=r"""比吉奥内模型替换 0.3.1（游戏构建2850，待验收）

固定使用此前捕获的霜降诅咒头盔（Frostcursed Plate Helm）模型、染色和材质。按装配角色身份限定三位主角，NPC和未知身份保持原版。背包图标替换，名称、说明、属性和原动作保持。

只有一个安装ZIP，不要解压后分别导入，不要寻找第二个安装包。
1. 在DMM禁用并移除旧0.3.0整包（包括Plugin和Resources条目），避免同资源重复挂载。
2. 将“比吉奥内模型替换-0.3.1-2850-DMM.zip”整包导入DMM一次。
3. 启用包内资源，并在ASI页确认BiJiAoNeiTiHuan已列出且启用。两个组件均必需；没有INI。
4. 重新挂载并重启游戏，验证读档、佩戴、卸下、角色切换及比吉奥内使用演出。

包内根目录BiJiAoNeiTiHuan.asi是角色校验插件，Resources是资源组件；没有Plugin子目录、dmm_pack.json或内层ZIP。本次只修复安装布局，ASI与53项资源沿用0.3.0，因此运行日志仍显示0.3.0。本地已核对ASI根目录格式及文件校验值；本次新布局尚待DMM实际导入与游戏验收。如果ASI页没有本插件，本次安装未完整，不代表插件已生效；保留DMM日志供排查。

身份校验使用装配节点的完整主角appearance白名单，不使用易变实例编号。未知演出对象不全局替换；NPC学者手持演出头盔保持原版。主角使用演出是目标范围，具体覆盖和贴合仍待实测。
运行日志：E:\RED MOD\mods\比吉奥内模型替换\research\actor-runtime\runtime.log。
本地检查不等于模型、染色或卸下逻辑已在游戏验证。助手未部署游戏目录。
撤销：在DMM禁用本包资源及BiJiAoNeiTiHuan插件，重新挂载并重启游戏。
"""
if __name__=='__main__':main()
