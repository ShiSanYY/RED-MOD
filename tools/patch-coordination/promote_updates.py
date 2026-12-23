"""Verify all seven first, then promote through the canonical packager."""
from build_updates import *
import importlib.util
packager=ROOT/'tools/maintenance/repackage_pinyin.py'
def load_packager():
 spec=importlib.util.spec_from_file_location('pinyin',packager);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def main():
 old=load_packager();records=[]
 # No baseline or dist mutation until every build and test has passed.
 for spec in SPECS:
  folder,name,version,*_=spec;mod=ROOT/'mods'/folder;out=mod/'build'/('patch-coordination-'+version)
  record=json.loads((out/'BUILD.json').read_text('utf8'))
  assert record['asi_sha256']==sha(out/(name+'.asi'))
  assert record['mutex_protocol_binary_verified'] and record['shared_mutex_fixture_passed']
  assert record['regressions'] and all(x['passed'] for x in record['regressions'])
  src=mod/record['source'];assert all(sha(src/p)==h for p,h in record['source_files'].items())
  records.append(record)
 assert len(json.loads((COMMON/'REGRESSIONS.json').read_text('utf8')))==12
 for file in ['test-normal.log','test-failure.log']:assert (COMMON/file).read_text().startswith('PASS')
 saved=COMMON/'repackage-before-update.py'
 if not saved.exists():shutil.copyfile(packager,saved)
 text=packager.read_text('utf8')
 for prior,record in zip(old.SPECS,records):
  folder,name,version=record['mod'],record['asi_name'][:-4],record['version'];assert prior[0]==folder
  text=text.replace(repr(name)+','+repr(prior[2]),repr(name)+','+repr(version),1)
  status='2026-09-13启动保护优化：统一自制ASI的进程级修改互斥，功能和按键沿用原版Mod；本地并发与回归检查通过，新二进制尚未进行游戏内验收。'
  assert repr(prior[6]) in text;text=text.replace(repr(prior[6]),repr(status),1)
 text=text.replace('本次仅重新封装，ASI及配置逐字节保持对应基线；','ASI与本次构建基线逐字节核对，INI配置沿用原交付；')
 # Historical summary is retained; the new delivery gets its own dated record.
 text=text.replace("pinyin-release-2026-09-12.json","pinyin-release-2026-09-13.json")
 for prior,record in zip(old.SPECS,records):
  folder,name,version=record['mod'],record['asi_name'][:-4],record['version'];mod=ROOT/'mods'/folder
  out=mod/'build'/('patch-coordination-'+version);baseline=mod/'build/pinyin-release'
  backup=mod/'build'/('before-patch-coordination-'+version)
  if not backup.exists():shutil.copytree(baseline,backup)
  old_input=json.loads((backup/'INPUT.json').read_text('utf8'))
  old_asi=next(n for n in old_input['entries'] if n.endswith('.asi'))
  for entry,digest in old_input['entries'].items():assert sha(backup/'payload'/entry)==digest
  shutil.copyfile(out/(name+'.asi'),baseline/'payload'/old_asi)
  current={**old_input,'source':str((out/(name+'.asi')).relative_to(mod)),
   'source_sha256':record['asi_sha256'],'evidence':str((out/'BUILD.json').relative_to(mod)),
   'patch_coordination':'v1','gameplay_verified':False,
   'previous_baseline':str(backup.relative_to(mod)),
   'entries':{p:sha(baseline/'payload'/p) for p in old_input['entries']}}
  (baseline/'INPUT.json').write_text(json.dumps(current,ensure_ascii=False,indent=2),encoding='utf8')
 packager.write_text(text,encoding='utf8')
 updated=load_packager();updated.main() # checks every package before old-package cleanup
 for prior,record in zip(old.SPECS,records):
  folder,name,version=record['mod'],record['asi_name'][:-4],record['version'];mod=ROOT/'mods'/folder
  title=updated.CHINESE[name];package=f'{title}-{version}-2850-DMM.zip'
  docs=mod/'research/patch-coordination';docs.mkdir(parents=True,exist_ok=True)
  old_readme=docs/'README-before-update.md'
  if not old_readme.exists():shutil.copyfile(mod/'README.md',old_readme)
  (docs/'VALIDATION.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
  readme=f'''# {title}

当前安装包：**{version}**，适配游戏 **1.0.0.2850**。

[DMM 安装包](dist/{package}) · [SHA-256](dist/{package}.sha256)

{prior[5]}

## 2026-09-13 启动保护优化

与其余自制 Mod 共用进程级修改互斥，防止启动时在同一代码页并发改权限。覆盖 Hook 安装、禁用和回滚；冥想的输入导入表修改也参与。原功能、按键与配置沿用上一交付版。

本地双 DLL 并发测试、相关功能回归、错误宿主拒绝、包完整性与 SHA-256 已通过。**本版二进制尚未做游戏内组合验收**，此前版本的验收不自动扩展到本版。第三方 CrimsonRoute 未参与本协调协议，第三方组合仍需验证。

## 安装与撤销

关闭游戏后，在 DMM 禁用七个旧版和同功能测试版，导入本次七个新版，每个功能只启用一份，重新挂载再启动。可以按需选择功能，但参与本次优化的自制 Mod 应使用同批新版，避免混装旧二进制。撤销时禁用对应 Mod、重新挂载并重启，不热卸载。

ZIP 为中文名，ASI 为 `{name}.asi`；INI 与日志名保持原样。本次未部署到游戏目录，未修改存档或退出游戏。

## 维护与证据

当前源码：`{record['source']}/`；构建及依赖：`build/patch-coordination-{version}/`。

公共保护代码及构建入口：[tools/patch-coordination](../../tools/patch-coordination/README.md)。统一封装仍使用 [repackage_pinyin.py](../../tools/maintenance/repackage_pinyin.py)，当前输入在 `build/pinyin-release/`。勿使用历史构建入口覆盖新版。

[本版验证](research/patch-coordination/VALIDATION.json) · [交付校验](research/pinyin-release/DELIVERY.json) · [上一版说明](research/patch-coordination/README-before-update.md)

旧安装包在新包全部校验通过后清理；旧二进制、配置和输入记录保留于 `build/before-patch-coordination-{version}/`，旧实现源码、依赖及失败诊断仍保留。dist 仅含当前安装包与校验文件。
'''
  (mod/'README.md').write_text(readme,encoding='utf8')
  out=mod/'build'/('patch-coordination-'+version)
  (out/'SEALED.json').write_text(json.dumps({'asi_sha256':record['asi_sha256'],'gameplay_verified':False},indent=2),encoding='utf8')
 root=ROOT/'README.md';content=root.read_text('utf8')
 for prior,record in zip(old.SPECS,records):
  title=updated.CHINESE[record['asi_name'][:-4]]
  content=content.replace(f'| {title} | {prior[2]} |',f'| {title} | {record["version"]} |')
  content=content.replace(f'{title}-{prior[2]}-2850-DMM.zip',f'{title}-{record["version"]}-2850-DMM.zip')
 content=content.replace('2026-09-12：七个Mod已按用户指定的中文ZIP、拼音ASI规则重新封装为正式包，适配游戏1.0.0.2850。冥想最新测试版及弓箭模型残留修复已获用户确认验收。','2026-09-13：七个 Mod 已更新进程级启动保护，适配游戏 1.0.0.2850。本地并发、回归和封装校验通过，新版二进制尚待游戏内组合验收。')
 content=content.replace('本次运行文件与配置保持对应基线不变，所有ZIP内容与SHA-256复核通过。升级动画1.0.2和提灯1.0.0未因本次重新封装增加游戏验收结论，详见各Mod README。','本次统一底层安装互斥，功能、按键与配置沿用旧版。七个自制 Mod 建议同批更新；第三方插件未参与本协议。详见[优化说明与维护入口](tools/patch-coordination/README.md)。')
 content=content.replace('pinyin-release-2026-09-12.json','pinyin-release-2026-09-13.json')
 root.write_text(content,encoding='utf8')
 rules=ROOT/'AGENTS.md';content=rules.read_text('utf8')
 line='- 2026-09-13 用户授权七个已交付 Mod 统一启动保护优化。新版采用 tools/patch-coordination 的进程级互斥协议 v1，构建入口 build_updates.py、regression.py，封装仍经 tools/maintenance/repackage_pinyin.py；旧库和旧实现保留，新源码在各 Mod src/patch-coordination-<版本>/。本地检查通过，新二进制尚待游戏内组合验收，未部署或主动退出游戏。新包校验后按长期规则清理旧安装包，旧二进制基线保留 build/before-patch-coordination-<版本>/。以后修改这些 Mod 应继续使用协调版依赖，不回退到旧库。'
 if line not in content:rules.write_text(content.replace('## 长期记录','## 长期记录\n\n'+line,1),encoding='utf8')
 print('PROMOTED AND SEALED SEVEN VERIFIED PACKAGES; GAMEPLAY STILL UNVERIFIED',flush=True)
if __name__=='__main__':main()
