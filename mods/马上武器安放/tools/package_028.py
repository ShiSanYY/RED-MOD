"""Reuse audited packager, with 0.2.8 evidence and immutable resource inputs."""
from pathlib import Path
M=Path(__file__).resolve().parents[1];O=M/'build/0.2.8'
assert not (O/'SEALED.json').exists()
(O/'USAGE.txt').write_text('''马上武器安放 0.2.8 渐显与动作衔接测试版（游戏构建2850）

本版修改：
1. 拔刀前半段持续渐显，移除每帧恢复全显的往返切换；新动作时钟出现前的手部挂点窗口先隐藏，超时/中断恢复。
2. 拔刀→持刀、持刀→收刀使用游戏原生三次缓入缓出曲线，仅在零权重切换起点生效；保留原时长与动作。
3. 自动记录实际渲染透明度、曲线计数和过渡，5秒刷新。已确认的骨骼跟随、位置/角度和0.2.6背部闪现修复保留。

重要：已通过本地回归及兼容检查，游戏视觉改善尚待验收。0.2.7虽然把透明度送到了渲染数据，用户仍未看到渐显；本版针对帧间切换做修正，不能预先保证效果。

安装和测试：
1. 由你自行退出游戏，在DMM更新本ZIP，确保只启用一个版本的马上武器安放。
2. 启用同包MaShangWuQiAnFang.asi与Resources，重新挂载后启动；INI与ASI保持同名。
3. 克里夫骑马原地拔副剑，保持2秒再收刀，重复3次；再试一次拔刀中途收刀或下马。
4. 观察开始是否还突然出现整把长剑、前半段是否渐显、末尾衔接是否改善、中断后剑是否正常恢复。
5. 回复结果即可；诊断自动写入 E:\\RED MOD\\mods\\马上武器安放\\research\\runtime，不用额外启动采样器。

本版保留左0.163米、前-0.023米、高1.694米及角度15/-14.4/6.4度。四份PAA/PAAC资源与0.2.6完全相同。
仅克里夫骑乘背部副剑及鞘。第三方CrimsonRoute完整修改范围未知，游戏内组合待验收。
撤销：由你退出游戏后，在DMM停用本Mod的ASI及Resources，再重新挂载。助手不自动部署、不退出游戏、不改原始资源或手动存档。
''',encoding='utf8')
s=(M/'tools/package_027.py').read_text('utf8').replace('0.2.7','0.2.8').replace('research/fade-blend-0.2.8','research/fade-failure-0.2.8')
start=s.index("    live_limit='");end=s.index("',\n    tests=",start)
s=s[:start]+"    live_limit='PID24060 installed 0.2.7: user fade failure; renderer alpha ramp observed in three draws; 1018 temporal groups show native linear .35s transition. 0.2.8 persistent fade and native cubic curve are local-tested only, game visuals pending; nine releases and 12 loaded ASIs audited'"+s[end+1:]
s=s.replace("replace('MaShangWuQiAnFang 0.2.6','MaShangWuQiAnFang 0.2.8')","replace('MaShangWuQiAnFang 0.2.7','MaShangWuQiAnFang 0.2.8')")
exec(compile(s,str(M/'tools/package_028.py'),'exec'))
