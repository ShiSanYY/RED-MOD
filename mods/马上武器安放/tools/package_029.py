"""Package only inside this Mod; game deployment remains user controlled."""
from pathlib import Path
M=Path(__file__).resolve().parents[1];O=M/'build/0.2.9'
assert not (O/'SEALED.json').exists()
(O/'USAGE.txt').write_text('''马上武器安放 0.2.9 骑马隐藏腰部主武器（游戏构建2850）

新增：克里夫骑马后隐藏仍挂在腰部的主剑与主剑鞘；主剑拔出到手部时恢复正常显示，腰部剑鞘继续隐藏；下马恢复原本显示状态。
只处理已确认的主剑/鞘模型与腰部挂点，不隐藏手持武器。未装备副剑时，新功能也可单独工作。原本被游戏隐藏的模型不会被强制显示。
保留0.2.8副剑渐显/原生缓入缓出尝试，以及已确认的骨骼跟随、位置角度和0.2.6背部闪现修复。0.2.8渐显和衔接尚未收到视觉验收，不视为已成功。

安装：
1. 由你在游戏关闭时，用DMM更新本ZIP，确保只启用一个版本。
2. 启用MaShangWuQiAnFang.asi和同包Resources，重新挂载后启动游戏。INI和ASI保持同名。
3. 克里夫上马：主剑和鞘应从腰部隐藏；拔主剑：手持主剑应正常显示；收回：腰部主剑应再次隐藏。
4. 下马：主剑和鞘恢复正常。再试一次手持主剑上马，以及骑马途中切换武器。
5. 反馈效果即可。隐藏/恢复/异常计数自动写入项目research/runtime，无需另行采样。

已完成：本地1000轮状态回归、读取与身份检查、原有安放/骨骼/渐显/曲线测试、双加载顺序钩子夹具、历史平地/障碍回放及ZIP校验。
待确认：游戏内新增隐藏和主武器拔收效果。封装时游戏未运行；最近实际模块审计为PID24060，无法把旧审计视作当前新版本实测。
四个钩子及动作资源不变；复用既有原生透明度接口，不改装备/按键/攻击动作。第三方CrimsonRoute完整修改范围未知。
位置仍为左0.163米、前-0.023米、高1.694米，角度15/-14.4/6.4度。
助手不自动部署，不修改游戏源文件或手动存档，不主动退出游戏。
撤销：由你退出游戏后，在DMM停用本Mod的ASI和Resources，重新挂载。
''',encoding='utf8')
s=(M/'tools/package_027.py').read_text('utf8').replace('0.2.7','0.2.9').replace('research/fade-blend-0.2.9','research/waist-hide-0.2.9')
start=s.index("    live_limit='");end=s.index("',\n    tests=",start)
s=s[:start]+"    live_limit='Game not running during 0.2.9 development; latest actual module evidence PID24060 retained. Historical actual main sword/sheath Pelvis_L socket rows reused. Waist hiding and main draw visibility locally tested, game verification pending; 0.2.8 visual acceptance still pending'"+s[end+1:]
s=s.replace("replace('MaShangWuQiAnFang 0.2.6','MaShangWuQiAnFang 0.2.9')","replace('MaShangWuQiAnFang 0.2.8','MaShangWuQiAnFang 0.2.9')")
exec(compile(s,str(M/'tools/package_029.py'),'exec'))
