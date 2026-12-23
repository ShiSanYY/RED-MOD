"""Called by the project's unified packager; verify before deleting old installers."""
from prepare_horse_stamina import *
from audit_horse_stamina import main as audit
import sys

def main():
 audit()
 sys.path.insert(0,str(ROOT/'tools/maintenance'))
 from validate_2944_semantics import main as semantic_gates
 semantic_gates()
 build=MOD/'build/horse-stamina-1.0.8';rec=json.loads((build/'BUILD.json').read_text('utf8'))
 old=MOD/'dist/无限生存-1.0.7-2944-DMM.zip';target=MOD/'dist/无限生存-1.0.8-2944-DMM.zip'
 require_old=old.exists()
 if not require_old:raise RuntimeError('Release already promoted or baseline missing; do not overwrite delivery blindly')
 assert sha(old.read_bytes())==old.with_suffix('.zip.sha256').read_text('utf8').split()[0]
 with zipfile.ZipFile(old) as z:
  assert z.testzip() is None;entries={n:z.read(n) for n in z.namelist()}
 original=dict(entries);entries['ShengCunHeLengQue.asi']=(build/'ShengCunHeLengQue.asi').read_bytes()
 assert sha(entries['ShengCunHeLengQue.asi'])==rec['asi_sha256']
 ini=original['ShengCunHeLengQue.ini'];assert b'InfiniteHorseStamina' not in ini
 entries['ShengCunHeLengQue.ini']=ini.rstrip(b'\r\n')+b'\r\nInfiniteHorseStamina=1\r\n'
 details='''无限生存 1.0.8 / 游戏1.0.0.2944

新增：当前骑乘马匹无限耐力，自动随上下马及换马识别。
仅处理确认属于当前坐骑的耐力，不对马匹血量或其他动物生效。
使用现有满耐力处理入口，分别核验客户端及服务器端；没有新增钩子。
原有无限血量、人物耐力、勇气、风雨项链零冷却及死亡保护功能保持。

ShengCunHeLengQue.ini 的 [Features] 新增 InfiniteHorseStamina=1。
1为开启，0为关闭；默认开启，修改后重启生效。可以独立于人物耐力开关。
旧INI不含此项时默认开启；保留自定义配置时可手动补上此行。

安装：你方便时自行退出游戏，在DMM停用旧无限生存，导入本ZIP并挂载后启动。
同功能只启用一份。不要同时启用 StaminaMaster 或其他马匹耐力插件。
撤销：在DMM禁用本Mod，重新挂载并重启；不热卸载，不改永久耐力上限。

验证：本地回归、实际生产识别代码的游戏进程只读检查、旧十Mod初始化状态与包校验通过。
新版ASI尚未在游戏中加载；持续疾驰、实际换马、特殊马型与游戏组合效果仍待验收。
无需现在演示；之后正常游玩时观察耐力和疾驰是否持续，再反馈即可。

参考 Stamina Master (Seth / shin234) 的开源研究，详见 STAMINA_MASTER_REFERENCE.txt。
该作者的原方案修改共享技能恢复倍率；本包保留当前坐骑范围，未直接合并其全局表修改或二进制。
支持以 character/appearance/4_riding/cd_r0002_00_horse/ 开头的已核验马匹外观族；未知对象安全拒绝。

助手未部署或修改游戏源目录、游戏进程、存档，也未启动或退出游戏。
'''
 entries['使用说明.txt']=details.encode('utf-8-sig')
 entries['第三方安装说明.txt']='本包只需已有DMM/ASI加载器，不需要额外安装StaminaMaster。其余历史依赖许可见THIRD_PARTY_NOTICES.txt。\n'.encode('utf-8-sig')
 upstream=json.loads((OUT/'UPSTREAM.json').read_text('utf8'))
 entries['STAMINA_MASTER_REFERENCE.txt']=(f"Research reference: Stamina Master by Seth / shin234\n{upstream['url']}\nCommit: {upstream['commit']}\n\nThe horse stamina mechanism was reviewed as research. This build uses the project's existing hooks and current-mount ownership checks, not the upstream global skill-table scaler or binary.\n\n"+upstream['license']).encode('utf8')
 assert entries['THIRD_PARTY_NOTICES.txt']==original['THIRD_PARTY_NOTICES.txt']
 payload=build/'payload';payload.mkdir(exist_ok=True)
 for n,b in entries.items():
  assert Path(n).name==n and not any(c in n for c in '/\\:')
  if n.endswith('.ini'):assert n[:-4]+'.asi' in entries
  (payload/n).write_bytes(b)
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(entries.items()):z.writestr(zipfile.ZipInfo(n,(2026,9,20,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(target) as z:assert z.testzip() is None and {n:z.read(n) for n in z.namelist()}==entries
 digest=sha(target.read_bytes());side=target.with_suffix('.zip.sha256');side.write_text(f'{digest}  {target.name}\n',encoding='utf8')
 assert side.read_text('utf8').split()[0]==sha(target.read_bytes())
 baseline=json.loads((OUT/'BASELINE.json').read_text('utf8'))
 for rel,value in baseline['delivered_packages'].items():
  p=ROOT/rel
  if p.parent==MOD/'dist':continue
  assert sha(p.read_bytes())==value
 report={'version':'1.0.8','package':str(target.relative_to(ROOT)),'sha256':digest,'asi_sha256':rec['asi_sha256'],
  'entries':{n:sha(b) for n,b in entries.items()},'local_checks_passed':True,'new_binary_loaded':False,'gameplay_verified':False,'deployed':False}
 save(OUT/'DELIVERY-1.0.8.json',report)
 # Old source archives are maintenance sources, not installation packages.
 cleanup=[]
 archived_checksum=BASELINE/'dist'/old.with_suffix('.zip.sha256').name
 for p in [old,old.with_suffix('.zip.sha256'),archived_checksum]:
  assert p.resolve().is_relative_to(MOD.resolve())
  cleanup.append({'path':str(p.relative_to(MOD)),'sha256':sha(p.read_bytes())});p.unlink()
 key=str(archived_checksum.relative_to(BASELINE))
 baseline['archived_checksum_receipt']={'path':key,'sha256':baseline['files'].pop(key),'removed_after_new_package_verified':True}
 save(OUT/'BASELINE.json',baseline)
 save(OUT/'CLEANUP-1.0.8.json',cleanup)
 assert sorted(p.name for p in (MOD/'dist').iterdir())==sorted([target.name,side.name])
 final=ROOT/'research/update-2944/FINAL-INTEGRITY.json'
 (OUT/'FINAL-INTEGRITY-before-1.0.8.json').write_bytes(final.read_bytes())
 packages=[]
 for p in sorted((ROOT/'mods').glob('*/dist/*-2944-DMM.zip')):
  checksum=sha(p.read_bytes());assert p.with_suffix('.zip.sha256').read_text('utf8').split()[0]==checksum
  with zipfile.ZipFile(p) as z:assert z.testzip() is None;count=len(z.namelist())
  packages.append({'package':str(p.relative_to(ROOT)),'sha256':checksum,'entries':count,'integrity':True})
 assert len(packages)==11;save(final,packages)
 print(json.dumps(report,ensure_ascii=True))
if __name__=='__main__':main()
