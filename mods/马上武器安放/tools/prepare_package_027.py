"""Prepare verified fade build and transition diagnostics; no game deployment."""
from pathlib import Path
import json,hashlib,shutil
M=Path(__file__).resolve().parents[1];O=M/'build/0.2.7';R=M/'research/fade-blend-0.2.7'
assert not (O/'SEALED.json').exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
shutil.copytree(M/'build/0.2.6/Resources',O/'Resources',dirs_exist_ok=True)
manifest=O/'Resources/manifest.json';data=json.loads(manifest.read_text('utf8'));data['version']='0.2.7'
for row in data['files']:
 p=O/'Resources/files'/row['path'];assert sha(p)==row['sha256']
manifest.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
(R/'RESOURCE-PATCH.json').write_text(json.dumps({'files':data['files'],'all_four_resources_identical_to_0_2_6':True,'animation_blend_changed':False,'gameplay_verified':False},indent=2),encoding='utf8')
(O/'USAGE.txt').write_text('''马上武器安放 0.2.7 渐显测试与过渡诊断版（构建2850）

已实现：克里夫骑马拔副剑时，剑按动画进度在前半段由透明渐显至原本透明度；暂停和速度变化跟随实际动画时钟。
保留：已确认的马骨骼跟随、位置（左0.163米/前-0.023米/高1.694米）、角度、0.2.6背部闪现修复和两段修改动作。
未完成：拔刀末尾到持刀的姿势平滑衔接，本包仍使用0.2.6的动作资源；不能称已修复。

安装：
1. 由你自行退出游戏后，在DMM用本ZIP更新旧“马上武器安放”，确保只启用一个版本。
2. 启用MaShangWuQiAnFang.asi及同包Resources，重新挂载后启动游戏；INI与ASI必须同名。
3. 进入克里夫骑马状态，原地拔副剑、持刀2秒、收刀，重复3次；再试一次拔刀途中尽早收刀。
4. 观察剑是否逐渐出现，收刀/中断后是否正常可见，以及背部闪现是否仍消失；完成后告知结果。
5. 过渡记录自动生成在 E:\\RED MOD\\mods\\马上武器安放\\research\\runtime\\transitions-0.2.7-*.bin，无需额外采样步骤。

限制：此版只通过本地回归，透明材质在游戏中的渐显观感尚待验证；不能把编译通过视为实机成功。
当前九个项目正式Mod的46入口与本Mod四入口无重叠；不新增钩子。CrimsonRoute完整第三方修改范围未知。
输出限项目目录，助手不自动部署、不改游戏源文件、不退出游戏、不修改手动存档。
撤销：由你退出游戏后，在DMM停用本Mod的ASI及Resources，重新挂载；正常退出前由游戏状态更新恢复本Mod临时改动。
''',encoding='utf8')
source=(M/'tools/package_026.py').read_text('utf8').replace('0.2.6','0.2.7').replace('research/refinement-0.2.7','research/fade-blend-0.2.7')
start=source.index("    live_limit='");end=source.index("',\n    tests=",start)
source=source[:start]+"    live_limit='PID18772 0.2.6 back flash accepted by user; 120s VM_READ capture, 3600 rows, 2 unstable rows discarded. Current nine releases/12 ASIs audited. Fade visual pending; temporal blending NOT modified and requires transition diagnostics"+source[end:]
source=source.replace("replace('MaShangWuQiAnFang 0.2.5','MaShangWuQiAnFang 0.2.7')","replace('MaShangWuQiAnFang 0.2.6','MaShangWuQiAnFang 0.2.7')")
(M/'tools/package_027.py').write_text(source,encoding='utf8')
(M/'tools/package.py').write_text("from pathlib import Path\nexec(compile((Path(__file__).with_name('package_027.py')).read_text('utf8'),str(Path(__file__).with_name('package_027.py')),'exec'))\n",encoding='utf8')
(R/'ACCEPTANCE-0.2.6.json').write_text(json.dumps({'version':'0.2.6','pid':18772,'user_feedback':'现在武器闪现的问题已经解决','accepted':['back flash during draw/stow'],'not_accepted':['draw to hold pose continuity'],'sealed_build':json.loads((M/'build/0.2.6/SEALED.json').read_text())},ensure_ascii=False,indent=2),encoding='utf8')
print('Prepared 0.2.7; four resources identical to accepted 0.2.6; blending pending')
