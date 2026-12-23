"""Prepare one DMM archive with directly included resource and ASI components."""
import ctypes,time
from build_resource_mod import ROOT,load,sha,json_bytes
VERSION='0.6.3'
def main():
 resource=ROOT/'build/animation-0.6.3/resources';record=load(resource/'BUILD.json')
 data={n:(resource/n).read_bytes() for n in record['entries']};assert all(sha(b)==record['entries'][n] for n,b in data.items())
 asi=ROOT/'build/animation-0.6.3/BiJiAoNeiTiHuan.asi';dll=ctypes.WinDLL(str(asi))
 for _ in range(50):
  if dll.BiJiAoNeiTiHuanStatus():break
  time.sleep(.1)
 assert dll.BiJiAoNeiTiHuanStatus()==3
 entries={'Resources/'+n:b for n,b in data.items()}
 entries['BiJiAoNeiTiHuan.asi']=asi.read_bytes()
 entries['安装说明.txt']=INSTRUCTIONS.encode('utf-8-sig')
 out=ROOT/'build/animation-bundle-0.6.3';out.mkdir(exist_ok=True)
 for name,b in entries.items():
  dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
 report=dict(name='比吉奥内模型替换',version=VERSION,kind='unified_runtime_root_asi',game_files_written=False,status='local_structure_checks_passed_game_acceptance_pending',entries={p:sha(b) for p,b in entries.items()},resource_count=49,host_rejection_passed=True,binary_version=VERSION,layout='root_asi_with_resource_subfolder',dmm_import_tested=False,game_tested=False)
 (out/'BUILD.json').write_bytes(json_bytes(report));print('Single DMM archive baseline: 49 resources + ASI; no nested ZIPs; live DMM import pending')
INSTRUCTIONS=r"""比吉奥内模型替换 0.6.3（游戏构建2850，动画装配修复，游戏效果待验收）

替换三位主角的比吉奥内为霜降诅咒头盔；NPC及欺诈者的费多拉保持原版。
新增动画装配入口，在创建模型前替换头盔；修正卸载列表记录大小错误。
本地回归通过，戴上/取下外观、手持贴合及动画后面部阴影仍须游戏验证。
面部阴影原因尚未最终确认，不能把本版称为已通过视觉验收。
恢复39份私有头盔预制体的原版连接点（包含左右手定位）；其余资源不变。固定染色仍未恢复。无INI。

安装：
1. 自行退出游戏，在DMM禁用并移除旧版比吉奥内的资源及ASI。
2. 整包导入“比吉奥内模型替换-0.6.3-2850-DMM.zip”一次。
3. 确认Resources和BiJiAoNeiTiHuan.asi均已启用，重新挂载再启动游戏。
4. 先检查普通装备，再连续播放两次戴上/取下；观察手持、戴上和动画结束后的脸部。
5. 同时检查原来佩戴的头盔能恢复，欺诈者的费多拉与NPC没有被替换。

仅一个ZIP，根目录ASI加Resources，无内层ZIP。若导入出现文件占用，停止重复导入。
日志：E:\RED MOD\mods\比吉奥内模型替换\research\actor-runtime\runtime.log。
助手未部署游戏目录，未修改存档或退出当前游戏。
撤销：在DMM禁用本包资源及ASI，重新挂载后重启游戏。
"""
if __name__=='__main__':main()
