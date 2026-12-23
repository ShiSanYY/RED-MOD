"""Promote the user-accepted 0.2.11; no rebuild or game deployment."""
from pathlib import Path
import json,hashlib,subprocess,sys
M=Path(__file__).resolve().parents[1];ROOT=M.parents[1];R=M/'research/release-0.2.11';R.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
test=M/'build/test-delivery/马上武器安放-0.2.11-2850-DMM.zip'
sealed=json.loads((M/'build/0.2.11/SEALED.json').read_text('utf8'));assert sha(test)==sealed['package_sha256']
accepted={'status':'user accepted','version':'0.2.11','user_feedback':'没问题 可以打包正式版，并给出简洁清晰的mod名和简介的中英文对照',
 'tested_package_sha256':sha(test),'scope':'User accepted the current tested configuration and requested release; does not establish all characters, weapon types, saves or third-party combinations.',
 'binary_version':'0.2.9','rebuilt':False,'deployed':False}
(R/'ACCEPTANCE.json').write_text(json.dumps(accepted,ensure_ascii=False,indent=2),encoding='utf8')
listing='''# 马上武器安放 / Horseback Weapon Placement

**中文简介**：克里夫骑马时，将副剑和剑鞘安放在马侧，并隐藏腰部主剑和剑鞘。拔出的武器正常显示，下马后恢复原位。

**English description**: Places Kliff’s secondary sword and scabbard on the horse’s side while mounted, and hides his waist-mounted primary sword and scabbard. Drawn weapons remain visible, and normal placement returns on dismount.
'''
(M/'MOD介绍-中英文.md').write_text(listing,encoding='utf8')
usage='''马上武器安放 / Horseback Weapon Placement
正式版 0.2.11 | Crimson Desert 1.0.0.2850

克里夫骑马时，将副剑和剑鞘安放在马侧并跟随马匹运动；隐藏腰部主剑和剑鞘，拔出的武器正常显示，下马恢复原位。
Places Kliff’s secondary sword and scabbard on the horse’s side while mounted. Hides his waist-mounted primary sword and scabbard, keeps drawn weapons visible, and restores normal placement on dismount.

安装：关闭游戏后，在DMM导入本ZIP，只启用一个版本的MaShangWuQiAnFang.asi及同包Resources，重新挂载并启动游戏。
Install: With the game closed, import this ZIP in DMM. Enable one copy of MaShangWuQiAnFang.asi and the included Resources, remount, then launch the game.

配置：MaShangWuQiAnFang.ini与ASI同名同目录。最终位置为左0.163米、前0.017米、高1.734米；倾斜8度、侧倾-14.4度、刀面6.4度。若DMM保留旧配置，请核对这些数值。修改后重新挂载并重启。
范围：仅克里夫及已识别的剑类模型/挂点；特殊武器及所有第三方组合未逐项验证。武器尺寸不同，贴合程度可能有差异。
Scope: Kliff and supported sword attachment slots. Special weapons and all third-party combinations have not been individually verified. Fit may vary with weapon size.

卸载：游戏关闭后，在DMM停用本Mod的ASI与Resources并重新挂载。
Uninstall: With the game closed, disable this mod’s ASI and Resources in DMM and remount.

本正式包沿用用户确认的ASI、INI与全部资源，只更新说明；内部ASI版本号为0.2.9，包版本为0.2.11。助手未部署或改动游戏源文件/存档。
'''
(R/'使用说明.txt').write_text(usage,encoding='utf-8-sig')
subprocess.run([sys.executable,str(ROOT/'tools/maintenance/repackage_pinyin.py'),'--promote-test-mod','马上武器安放'],check=True)
report=json.loads((R/'DELIVERY.json').read_text('utf8'));package=M/report['package'];assert sha(package)==report['sha256']
removed=[]
for p in M.rglob('马上武器安放-*.zip'):
 if p==package:continue
 assert p.resolve().is_relative_to(M.resolve())
 removed.append({'path':str(p.relative_to(M)),'sha256':sha(p)});p.unlink()
 check=p.with_suffix('.zip.sha256')
 if check.exists():check.unlink()
(R/'CLEANUP.json').write_text(json.dumps({'removed':removed,'verified_release_sha256':report['sha256']},ensure_ascii=False,indent=2),encoding='utf8')
print('Formal release verified; old test packages removed; code and research retained')
