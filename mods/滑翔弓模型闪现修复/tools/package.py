from pathlib import Path
import hashlib,json,zipfile,shutil
R=Path(__file__).resolve().parents[1];B=R/'build/candidate-0.1.0';D=R/'dist'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not (B/'PUBLISHED.json').exists(),'already packaged'
v=json.loads((B/'verification-live.json').read_text())
binary=(B/'CrimsonBackBowHide.asi').read_bytes()
assert v['asi_sha256']==sha(binary) and v['live_entry_checks'] and v['reader']['valid']
for n in ['policy','frame','load']:assert (B/(n+'-results.txt')).read_text('utf-8-sig').startswith('PASS ')
readme='''背部弓箭永久隐藏 0.1.0 测试版
适配游戏1.0.0.2850，当前支持克里夫。

功能：自动隐藏背部挂点上的弓、箭袋及箭支共7个部件，无需按键。
只覆盖目标模型透明度，不修改装备栏、火枪、弹药、伤害、模型文件或存档。
切换至手部或未知挂点时不应用隐藏；不承诺其他角色或新增弓箭模型。

安装：DMM导入本ZIP并启用，按管理器流程挂载后重新启动游戏。
可与当前项目的提灯、闲置动作、冥想Mod同时使用；入口分离和加载顺序已做本地模拟，完整游戏共用仍待验证。
检查：装备火枪，连续滑翔并结束多次，确认背部弓箭不再闪现、火枪和正常移动不受影响。
撤销：DMM禁用本Mod，重新挂载并重启。不要在运行中热卸载。

本地测试、当前游戏入口及7个模型的只读核验、安装包完整性校验通过。
尚未安装到游戏内验证，不把构建通过当作实际消除闪现的保证。
版本或读取状态不匹配时不进行模型修改。助手未部署到游戏目录。
'''
entries={'CrimsonBackBowHide.asi':binary,'使用说明.txt':readme.encode('utf-8-sig'),'THIRD_PARTY_NOTICES.txt':(R/'THIRD_PARTY_NOTICES.txt').read_bytes()}
D.mkdir(exist_ok=True);target=D/'背部弓箭永久隐藏-0.1.0-2850-DMM.zip'
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
 for name,data in entries.items():z.writestr(name,data)
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None and set(z.namelist())==set(entries)
 for name,data in entries.items():assert z.read(name)==data
digest=sha(target.read_bytes());check=target.with_suffix('.zip.sha256');check.write_text(digest+'  '+target.name+'\n',encoding='utf8')
assert check.read_text('utf8').split()[0]==sha(target.read_bytes())
shutil.copytree(R/'src',B/'src-snapshot')
report={'package':target.name,'package_sha256':digest,'asi_sha256':sha(binary),'version':'0.1.0','gameplay_verified':False,'game_files_written':False,'verification':v,
 'sources':[{'path':str(p.relative_to(R)),'sha256':sha(p.read_bytes())} for d in ['src','tools','tests'] for p in sorted((R/d).rglob('*')) if p.is_file() and '__pycache__' not in p.parts]}
(B/'PUBLISHED.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
(R/'research/delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
for old in D.rglob('*'):
 if old.is_file() and old not in (target,check) and (old.name.endswith('.zip') or old.name.endswith('.zip.sha256')):
  assert old.resolve().is_relative_to(D.resolve());old.unlink()
print(json.dumps({'package':str(target),'sha256':digest,'verified':True},ensure_ascii=True))
