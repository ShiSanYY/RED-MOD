"""Package verified 2944 maintenance baselines through the common release entry."""
from audit_2944 import ROOT,OUT,NEW,sha,save
import json,zipfile,shutil
RELEASES=[
 ('滑翔弓模型闪现修复','滑翔弓模型修复','GongMoXingXiuFu','1.0.2'),
 ('火枪免装弹','火枪免装弹','HuoQiangMianZhuangDan','1.0.7'),
 ('冥想功能','冥想','MingXiang','1.7.16'),
 ('取消收武器警惕状态','取消收武器警戒','QuXiaoJingJieZhuangTai','1.0.3'),
 ('提灯按需显示','提灯按需隐藏','TiDengYinCang','1.0.2'),
 ('无限生存与风雨项链零冷却','无限生存','ShengCunHeLengQue','1.0.7'),
 ('猫猫','猫猫','MaoMao','0.2.1'),
 ('技能升级解限和派遣任务要求解除','全技能满级与派遣解限','JiNeng','0.3.8'),
 ('马上武器安放','马上武器安放','MaShangWuQiAnFang','0.2.16'),
 ('比吉奥内模型替换','比吉奥内模型替换','BiJiAoNeiTiHuan','0.6.6')]

def prepare():
 """Materialize reviewable payloads without replacing any current packages."""
 assert sha(NEW.read_bytes())=='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
 for folder,title,stem,version in RELEASES:
  m=ROOT/'mods'/folder;out=m/'build/game-2944';payload=out/'payload';record=json.loads((out/'BUILD.json').read_text('utf8'))
  assert record['version']==version and record['game_build']=='1.0.0.2944'
  binary=(out/(stem+'.asi')).read_bytes();assert sha(binary)==record['asi_sha256']
  prior=list((m/'dist').glob('*-2850-DMM.zip'));assert len(prior)==1
  with zipfile.ZipFile(prior[0]) as z:
   assert z.testzip() is None
   old={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
  baseline=out/'previous-delivery';baseline.mkdir(exist_ok=True)
  for n,data in old.items():
   p=baseline/n;assert p.resolve().is_relative_to(baseline.resolve());p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  save(out/'PREVIOUS.json',{'package':str(prior[0].relative_to(ROOT)),'sha256':sha(prior[0].read_bytes()),'entries':{n:sha(b) for n,b in old.items()}})
  entries={n:b for n,b in old.items() if n.endswith('.ini') or n=='THIRD_PARTY_NOTICES.txt'}
  entries[stem+'.asi']=binary
  resources=out/'Resources' if folder=='比吉奥内模型替换' else m/'build/update-2944/Resources' if folder=='马上武器安放' else None
  if resources:
   manifest=json.loads((resources/'manifest.json').read_text('utf8'));assert manifest['game_build']=='1.0.0.2944'
   manifest['description']=title+'，游戏2944适配资源；配套ASI '+version+'，游戏内效果待验收。'
   (resources/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
   info=resources/'modinfo.json'
   if info.exists():
    value=json.loads(info.read_text('utf8'));value['version']=version;info.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
   for row in manifest['files']:assert sha((resources/'files'/row['path']).read_bytes())==row['sha256']
   entries.update({'Resources/'+p.relative_to(resources).as_posix():p.read_bytes() for p in resources.rglob('*') if p.is_file()})
  text=(f'{title} {version}\n适配《红色沙漠》1.0.0.2944。\n\n'
   '本次更新调整新版函数位置、必要组件读取和资源表。保留原有功能与设置；本地编译、回归及只读检查见项目 research/update-2944。\n'
   '新版尚未完成游戏内功能与组合验收，构建通过不代表游戏内效果已确认。\n\n'
   '安装：在DMM停用旧版同功能Mod，导入本ZIP，启用一份并正常挂载，然后自行重启游戏。不要同时启用2850旧ASI。\n'
   '撤销：在DMM禁用本Mod，重新挂载并重启游戏，不在运行中热卸载。\n'
   +('配置：'+stem+'.ini与'+stem+'.asi置于同一目录；保留原版设置，可将旧自定义数值填入新配置后重启。\n' if any(n.endswith('.ini') for n in entries) else '本Mod无INI配置文件。\n')
   +'旧版完整功能说明随附“功能与限制.txt”；其中旧版验收和版本说明仅作为历史记录。\n'
   +'本次未自动部署至游戏目录、写游戏进程或操作存档。\n')
  previous_text=next((b for n,b in old.items() if n=='使用说明.txt'),b'')
  entries['功能与限制.txt']=previous_text;entries['使用说明.txt']=text.encode('utf-8-sig')
  assert all(n==stem+'.ini' for n in entries if n.lower().endswith('.ini'))
  payload.mkdir(exist_ok=True)
  for n,data in entries.items():
   p=payload/n;assert p.resolve().is_relative_to(payload.resolve());p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  save(out/'PACKAGE.json',{'name':title,'version':version,'stem':stem,'build':'2944','entries':{n:sha(b) for n,b in entries.items()},'gameplay_verified':False,'deployed':False})
  print('prepared',title,version,len(entries))

def release():
 ready=json.loads((OUT/'RELEASE-READY.json').read_text('utf8'))
 assert ready['local_checks_passed'] is True and ready['gameplay_verified'] is False
 live=json.loads((ROOT/'mods/冥想功能/research/update-2944/LIVE-READER.json').read_text('utf8'))
 assert all(live.get(k) is True for k in ('day_clock','menu_event','native_input','sequence_lifecycle','equipment','sequence_context'))
 assert live.get('dance_mask')==31 and live.get('action_mask')==2047 and live.get('game_writes') is False
 assert not json.loads((OUT/'GUARD-CHECKS.json').read_text('utf8'))['errors']
 assert not json.loads((OUT/'HOOK-RANGES.json').read_text('utf8'))['overlaps']
 assert json.loads((OUT/'LIVE-HOOKS.json').read_text('utf8'))['all_original'] is True
 reports=[]
 for folder,title,stem,version in RELEASES:
  m=ROOT/'mods'/folder;out=m/'build/game-2944';rec=json.loads((out/'PACKAGE.json').read_text('utf8'))
  entries={n:(out/'payload'/n).read_bytes() for n in rec['entries']};assert all(sha(b)==rec['entries'][n] for n,b in entries.items())
  assert sha(entries[stem+'.asi'])==json.loads((out/'BUILD.json').read_text('utf8'))['asi_sha256']
  target=m/'dist'/f'{title}-{version}-2944-DMM.zip'
  with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
   for n,b in sorted(entries.items()):
    info=zipfile.ZipInfo(n,(2026,9,18,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
  with zipfile.ZipFile(target) as z:assert z.testzip() is None and set(z.namelist())==set(entries) and all(z.read(n)==b for n,b in entries.items())
  digest=sha(target.read_bytes());check=target.with_suffix('.zip.sha256');check.write_text(f'{digest}  {target.name}\n',encoding='utf8');assert check.read_text('utf8').split()[0]==digest
  report={**rec,'package':str(target.relative_to(ROOT)),'sha256':digest,'status':'local checks passed; gameplay pending'}
  save(m/'research/update-2944/DELIVERY.json',report);reports.append((m,target,check,report))
 # No old installer is removed until all ten new packages are verified.
 for m,target,check,report in reports:
  removed=[]
  for p in m.rglob('*'):
   if not p.is_file() or p in (target,check) or not p.name.endswith(('.zip','.zip.sha256')):continue
   if '-DMM' not in p.name and p.parent!=m/'dist':continue
   assert p.resolve().is_relative_to(m.resolve())
   removed.append({'path':str(p.relative_to(m)),'sha256':sha(p.read_bytes())});p.unlink()
  save(m/'research/update-2944/CLEANUP.json',removed)
 save(OUT/'DELIVERY.json',[r for m,t,c,r in reports]);print('Verified and packaged all ten 2944 ASIs; gameplay pending.')
