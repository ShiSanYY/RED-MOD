"""Repackage frozen, verified payloads; never write outside this project.

Re-run using each Mod's build/pinyin-release payload and INPUT.json.
Legacy build scripts are historical; this is the current naming entry point.
"""
from pathlib import Path
import hashlib, json, zipfile, shutil

ROOT = Path(__file__).resolve().parents[2]
SPECS = [
 ('技能升级解限和派遣任务要求解除','JiNeng','0.3.7','build/test-delivery/技能升级解限和派遣任务要求解除-0.3.7-2850-DMM.zip','build/test-0.3.7/BUILD.json','名称 / Name：全技能满级与派遣解限 / Max All Skills & Unrestricted Dispatch\n简介 / Description：自动解锁并满级所有角色技能，取消派遣技能要求。\nAutomatically unlocks and maxes all characters’ skills and removes dispatch skill requirements.\n使用 / Instructions：通过DMM安装并重启游戏，读档后等待“技能升级完毕”弹窗；已全部满级时不弹窗。\nInstall via DMM and restart the game. Load a save and wait for the “技能升级完毕” (Skill upgrades complete) popup. No popup appears if all skills are already maxed.\n停用不会撤回游戏已保存的技能。','2026-09-13用户确认0.3.7本次技能学习停滞修复验收通过。原样保留已验收ASI与INI，不重建；不扩大到未报告的存档、角色或第三方组合。验收绑定research/stall-10074/ACCEPTANCE-0.3.7.json。'),
 ('滑翔弓模型闪现修复','GongMoXingXiuFu','1.0.1','dist/背部弓箭永久隐藏-0.1.0-2850-DMM.zip','build/candidate-0.1.0/PUBLISHED.json','自动永久隐藏克里夫背部弓、箭袋和箭支；手部弓、火枪及其他装备保持原逻辑。','2026-09-13启动保护优化：统一自制ASI的进程级修改互斥，功能和按键沿用原版Mod；本地并发与回归检查通过，新二进制尚未进行游戏内验收。'),
 ('火枪免装弹','HuoQiangMianZhuangDan','1.0.6','dist/CrimsonFirearmReload-1.0.1-2850-candidate-DMM.zip','build/update-2850/BUILD.json','跳过玩家火枪装弹等待，保留逐次按键射击；克里夫骑马普通火枪与马下火枪均可连续开火。','2026-09-15用户实测1.0.6：克里夫骑马普通火枪装填等待已跳过，马下仍正常跳过。骑马开枪后仍有一瞬姿势闪动，看不清是否装填或正常回枪；不能声称视觉动作完全消失。其他角色与武器待验证；只读计数与详细边界见该Mod研究记录。'),
 ('冥想功能', 'MingXiang', '1.7.15', 'build/speed-effects-2850/CrimsonMeditation-speed-effects-preview-DMM.zip', 'build/speed-effects-2850/PREVIEW.json', 'F11依据1.7.13采样及本次真实模型保存结果：主剑右移11.3厘米、后移0.4厘米，人物局部Y轴转向增加25.5度；副剑右移2.5厘米、前移6.9厘米，局部X/Y/Z旋转增量4.3/19/3.6度。按YXZ顺序围绕20%插入锚点旋转，不叠加1.7.14调整。当前两剑真实网格未发现表面相交，其他装备尺寸未逐项验证。篝火正前方1米，可交互，起身保留，起身后计时24游戏小时，冥想期间不计时，退出不留存。F11首次需5段演出定义全部进入缓存后等概率抽选，未齐本次不播放，稍后重试；之后按编号循环，日志记录首次缓存掩码和结果。F10完整坐下接盘坐，单手剑及鞘隐藏，入鞘双手剑右侧摆放，剑柄朝前，无新篝火。F12保留11段闲置动作、首次随机随后循环。盘坐按住空格加速，方向起身；NPC目标15倍、环境动画8倍、主角和火焰正常速度。MingXiang.ini与ASI同目录，四个键码修改后重启。安装前在DMM禁用旧冥想及旧独立闲置动作，仅启用一份。', '1.7.15仅更新F11摆放；39组本地回归、火枪双加载顺序和保存矩阵核对通过。本次采样与生产计算位置误差小于1.2毫米；游戏内新外观及组合待验收。'),
 ('取消收武器警惕状态','QuXiaoJingJieZhuangTai','1.0.2','dist/CrimsonSheathedMovement-1.0.1-2850-candidate-DMM.zip','build/update-2850/BUILD.json','收起武器时使用普通待机与移动，拔出武器保持原版。','2026-09-13启动保护优化：统一自制ASI的进程级修改互斥，功能和按键沿用原版Mod；本地并发与回归检查通过，新二进制尚未进行游戏内验收。'),
 ('提灯按需显示','TiDengYinCang','1.0.1','dist/CrimsonLanternVisibility.zip','build/release-1.0.0/PUBLISHED.json','提灯举起显示，放下隐藏提灯及挂环；原版灯光、火焰与照明不变，无动作替换。','2026-09-13启动保护优化：统一自制ASI的进程级修改互斥，功能和按键沿用原版Mod；本地并发与回归检查通过，新二进制尚未进行游戏内验收。'),
 ('无限生存与风雨项链零冷却','ShengCunHeLengQue','1.0.6','dist/CrimsonSurvival-1.0.4-2850-candidate-DMM.zip','build/update-2850/BUILD.json','无限血量、耐力、勇气与风雨项链零冷却，保留原有独立配置及死亡保护范围。','2026-09-13启动保护优化：统一自制ASI的进程级修改互斥，功能和按键沿用原版Mod；本地并发与回归检查通过，新二进制尚未进行游戏内验收。'),
]
sha = lambda b: hashlib.sha256(b).hexdigest()
SPECS.append(('猫猫','MaoMao','0.2.0','research/temporary-trial/猫猫-0.2.0-2850-DMM.zip','research/temporary-trial/VALIDATION.json','名称 / Name：猫猫 / Shoulder Cat\n按F9给当前出战且已拥有的猫装备羁绊符咒，再按一次卸下。背包没有时临时补发一枚，卸下后仅清理本Mod补发的实例；已有符咒保留。\nPress F9 to perch your active cat on your shoulder; press again to let it down. A temporary charm is supplied when needed and removed after unequipping.\n背包需留空位。F9与自动寻路冲突时请关闭自动寻路对应快捷键。\n限制：临时物品来源仅在本次运行中记录，退出或读档前请按F9完成卸下清理；不支持跨读档、重启恢复清理。','2026-09-15用户确认无问题并授权正式封装。日志确认三枚临时符咒分别完成补发、装备、卸下、清除；已有符咒装卸正常。二进制原样转正式，不扩大到跨读档、重启或全部第三方组合。'))
CHINESE = dict(zip([s[1] for s in SPECS], ['全技能满级与派遣解限','滑翔弓模型修复','火枪免装弹','冥想','取消收武器警戒','提灯按需隐藏','无限生存']))
CHINESE['MaoMao']='猫猫'
def save(p, data):
 p.parent.mkdir(parents=True, exist_ok=True)
 p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

def main(folder=None):
 specs=[s for s in SPECS if folder is None or s[0]==folder]
 if not specs:raise ValueError('Unknown or retired Mod: '+str(folder))
 reports=[]
 for folder,name,version,source,evidence,effect,status in specs:
  m=ROOT/'mods'/folder; b=m/'build/pinyin-release'; payload=b/'payload'
  if not (b/'INPUT.json').exists():
   p=m/source
   with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
   binary=[v for k,v in entries.items() if k.endswith('.asi')]
   assert len(binary)==1
   if folder=='体术与勇气动作':evidence='build/1.0.2/PUBLISHED.json'
   record=json.loads((m/evidence).read_text('utf-8-sig'))
   assert record['asi_sha256']==sha(binary[0]), (folder,'evidence mismatch')
   payload.mkdir(parents=True,exist_ok=True)
   for n,data in entries.items():
    dest=payload/n; assert dest.resolve().is_relative_to(payload.resolve())
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
   save(b/'INPUT.json',{'source':source,'source_sha256':sha(p.read_bytes()),'evidence':evidence,'entries':{n:sha(v) for n,v in entries.items()}})
  baseline=json.loads((b/'INPUT.json').read_text('utf8'))
  original={n:(payload/n).read_bytes() for n in baseline['entries']}
  assert all(sha(original[n])==h for n,h in baseline['entries'].items())
  if name=='JiNeng':
   accepted=json.loads((m/'research/stall-10074/ACCEPTANCE-0.3.7.json').read_text('utf8'))
   assert accepted['status']=='user accepted' and accepted['version']==version
   assert sha(original['JiNeng.asi'])==accepted['asi_sha256']
  entries={n:v for n,v in original.items() if n.endswith(('.asi','.ini')) or n=='THIRD_PARTY_NOTICES.txt'}
  asis=[n for n in entries if n.endswith('.asi')];assert len(asis)==1, 'Expected exactly one input ASI'
  old_asi=asis[0]
  entries[name+'.asi']=entries.pop(old_asi)
  assert all(n==name+'.ini' for n in entries if n.lower().endswith('.ini')), 'INI must match ASI stem/case'
  readme=f'{name} {version} 正式包\n适配游戏1.0.0.2850。\n\n{effect}\n\n{status}\nASI与本次构建基线逐字节核对，INI配置与本次封装输入核对一致；内部文件名、日志名保留以兼容读取逻辑。\n\n配置：INI与ASI同名并置于同一目录，修改后重启；旧版自定义设置请复制到新INI。\n安装：在DMM禁用旧版及同功能测试模块，导入本ZIP，仅启用一份，正常挂载后重启游戏。\n撤销：DMM禁用本Mod，重新挂载并重启；不在运行中热卸载。\n助手未部署至游戏源目录，未修改游戏源文件或手动存档。\n版本、角色及其他限制详见项目内对应Mod的README.md。\n'
  readme=readme.replace(f'{name} {version}',f'{CHINESE[name]} {version}').replace('内部文件名、日志名保留以兼容读取逻辑。',f'ASI文件名改为{name}.asi；INI文件名与ASI主体一致；日志名保留。')
  if not any(n.lower().endswith('.ini') for n in entries):
   readme=readme.replace('，INI配置与本次封装输入核对一致','').replace('；INI文件名与ASI主体一致','')
   readme=readme.replace('配置：INI与ASI同名并置于同一目录，修改后重启；旧版自定义设置请复制到新INI。','配置：本Mod无INI配置文件。')
  entries['使用说明.txt']=readme.encode('utf-8-sig')
  target=m/'dist'/f'{CHINESE[name]}-{version}-2850-DMM.zip'
  target.parent.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
   for n,data in entries.items():
    info=zipfile.ZipInfo(n,date_time=(2026,9,12,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(info,data)
  with zipfile.ZipFile(target) as z:
   assert z.testzip() is None and set(z.namelist())==set(entries)
   assert all(z.read(n)==v for n,v in entries.items())
  digest=sha(target.read_bytes());check=target.with_suffix('.zip.sha256')
  check.write_text(f'{digest}  {target.name}\n',encoding='utf8')
  assert check.read_text('utf8').split()[0]==sha(target.read_bytes())
  report={'name':CHINESE[name],'asi_name':name+'.asi','renamed_from':old_asi,'version':version,'package':str(target.relative_to(ROOT)),'sha256':digest,'entries':{n:sha(v) for n,v in entries.items()},'baseline':baseline,'status':status,'binary_and_config_unchanged':True,'game_files_written':False}
  save(m/'research/pinyin-release/DELIVERY.json',report)
  (b/'使用说明.txt').write_text(readme,encoding='utf8')
  reports.append(report)
 # All seven packages verified before any cleanup.
 for spec,report in zip(specs,reports):
  m=ROOT/'mods'/spec[0];dist=m/'dist';target=ROOT/report['package'];keep={target,target.with_suffix('.zip.sha256')};deleted=[]
  for p in list(dist.rglob('*')):
   if not p.is_file() or p in keep:continue
   assert p.resolve().is_relative_to(m.resolve())
   if p.name.endswith(('.zip','.zip.sha256')) and '-Source.zip' not in p.name:
    deleted.append({'path':str(p.relative_to(m)),'sha256':sha(p.read_bytes())});p.unlink()
   else:
    dest=m/'build/legacy-dist-maintenance'/p.relative_to(dist)
    assert dest.resolve().is_relative_to(m.resolve());dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():assert dest.read_bytes()==p.read_bytes();p.unlink()
    else:shutil.move(str(p),str(dest))
  # Retire preview / failed install ZIPs outside dist; retain source and research archives.
  for base in [m/'build',m/'research']:
   for p in base.rglob('*.zip'):
    if 'third_party' in p.parts or 'legacy-dist-maintenance' in p.parts:continue
    if 'DMM' not in p.name:continue
    assert p.resolve().is_relative_to(m.resolve())
    deleted.append({'path':str(p.relative_to(m)),'sha256':sha(p.read_bytes())});p.unlink()
    c=p.with_suffix('.zip.sha256')
    if c.exists():c.unlink()
  for p in sorted(dist.rglob('*'),key=lambda p:len(p.parts),reverse=True):
   if p.is_dir() and not any(p.iterdir()):p.rmdir()
  cleanup=m/'research/pinyin-release/CLEANUP.json'
  previous=json.loads(cleanup.read_text('utf8')) if cleanup.exists() else []
  save(cleanup,previous+deleted)
  assert set(dist.iterdir())==keep
 summary=ROOT/'tools/maintenance/pinyin-release-2026-09-13.json'
 previous=json.loads(summary.read_text('utf8')) if summary.exists() else []
 active={s[1]+'.asi' for s in SPECS};updated={r['asi_name'] for r in reports}
 save(summary,[r for r in previous if r['asi_name'] in active-updated]+reports)
 print(json.dumps([{'package':r['package'],'sha256':r['sha256']} for r in reports],ensure_ascii=True,indent=2))

def package_verified_test(folder):
 """Explicit test-only packaging; does not republish or clean other Mods."""
 m=(ROOT/'mods'/folder).resolve()
 assert m.is_relative_to((ROOT/'mods').resolve()) and m.parent==(ROOT/'mods').resolve()
 if folder=='劲法颜色调整':
  gate=json.loads((m/'research/integration-status.json').read_text('utf8'))
  assert gate['packaging_allowed'], 'User requires combined fixes/sampling readiness; do not package partial JinFa updates'
 b=m/'build/pinyin-release';baseline=json.loads((b/'INPUT.json').read_text('utf8'))
 assert baseline['status']=='test candidate'
 record_path=(m/baseline['build_record']).resolve();assert record_path.is_relative_to(m)
 record=json.loads(record_path.read_text('utf8'))
 assert record['status']=='test; gameplay verification pending' and record['version']==baseline['version']
 game_build=record.get('game_build','1.0.0.2850')
 assert game_build in ('1.0.0.2850','1.0.0.2944','1.0.0.2949')
 if game_build=='1.0.0.2949' and folder=='寻路':
  assert baseline['asi_name']=='XunLu.asi' and record['version'] in ('0.1.0','0.1.1')
  assert record['exe_sha256']=='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
  gate_dir='research/dashed-connector' if record['version']=='0.1.1' else 'research/compat-2949'
  gate=json.loads((m/gate_dir/'VALIDATION.json').read_text('utf8'))
  assert gate['offline_passed'] and all(x['passed'] for x in gate['checks'])
  assert gate['asi_sha256']==record['asi_sha256'] and gate['game_sha256']==record['exe_sha256']
  assert gate['ini_sha256']==baseline['entries']['XunLu.ini']
  if record['version']=='0.1.1':
   connector=json.loads((m/gate_dir/'CONNECTOR-TESTS.json').read_text('utf8'))
   assert connector['offline_passed'] and all(x['passed'] for x in connector['checks'])
   assert connector['asi_sha256']==record['asi_sha256']
   assert connector['cpp_sha256']==sha((m/'src/connector.cpp').read_bytes())
   assert record['game_hooks_unchanged'] is True
   live=json.loads((m/gate_dir/'live-before.json').read_text('utf8'))
   assert all((s['original'] or s['known_xunlu_callback']) and not s['overlap'] for s in live['slots'])
  for n,h in record['offline_reports'].items():assert sha((m/n).read_bytes())==h
 elif game_build=='1.0.0.2949':
  assert folder=='劲法颜色调整' and baseline['asi_name']=='JinFaYanSe.asi'
  assert record['version']=='0.2.2'
  assert record['exe_sha256']=='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
  assert record['test_scope']=='captured Kliff teal illusion only; darker private RGB; registration and other green effects unresolved'
  assert record['hooks_unchanged_from_0_2_1'] is True
  for n,h in record['offline_reports'].items():assert sha((m/n).read_bytes())==h
  for n,h in record['external_dependencies'].items():
   p=(ROOT/n).resolve();assert p.is_relative_to(ROOT/'mods') and sha(p.read_bytes())==h
 if game_build=='1.0.0.2944':
  # A new Mod's bounded core test is separate from migration of older releases.
  assert folder=='劲法颜色调整' and baseline['asi_name']=='JinFaYanSe.asi'
  assert record['exe_sha256']=='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
  scopes={'0.1.0':'focus fragments, focus filter, green illusion only',
          '0.2.0':'focus edges and four scoped courage assets; phantom diagnostics; body flow unresolved'}
  assert record['test_scope']==scopes[record['version']]
  if record['version']=='0.2.0':
   assert set(record['offline_reports'])=={'build/expanded-verification.json','build/focus-edges/VERIFICATION.json','build/courage-assets/VERIFICATION.json'}
   for n,h in record['offline_reports'].items():assert sha((m/n).read_bytes())==h
  for n,h in record['external_dependencies'].items():
   p=(ROOT/n).resolve();assert p.is_relative_to(ROOT/'mods') and sha(p.read_bytes())==h
 entries={}
 for n,h in baseline['entries'].items():
  assert '\\' not in n and ':' not in n and not n.startswith('/') and '..' not in n.split('/')
  assert Path(n).name==n or n=='Resources/manifest.json' or n.startswith('Resources/files/')
  source=(b/'payload'/n).resolve();assert source.is_relative_to((b/'payload').resolve())
  data=source.read_bytes();assert sha(data)==h;entries[n]=data
 assert {p.relative_to(b/'payload').as_posix() for p in (b/'payload').rglob('*') if p.is_file()}==set(entries)
 if any(n.startswith('Resources/') for n in entries):
  manifest=json.loads(entries['Resources/manifest.json'])
  assert manifest['files_root']=='files' and manifest['game_build']==game_build
  resources={'Resources/files/'+item['path']:item for item in manifest['files']}
  assert len(resources)==len(manifest['files'])==manifest['file_count']
  assert set(resources)=={n for n in entries if n.startswith('Resources/files/')}
  assert all(not n.lower().endswith(('.asi','.ini','.exe','.dll')) for n in resources)
  assert all(sha(entries[n])==item['sha256'] and len(entries[n])==item['size'] for n,item in resources.items())
 asi=baseline['asi_name'];assert sha(entries[asi])==record['asi_sha256']
 assert all(n==Path(asi).stem+'.ini' for n in entries if n.lower().endswith('.ini')), 'INI must match ASI stem/case'
 assert sum(n.endswith('.asi') for n in entries)==1
 for n,h in record['sources'].items():
  p=(m/n).resolve();assert p.is_relative_to(m) and sha(p.read_bytes())==h
 for n,h in record['tests'].items():assert sha((record_path.parent/n).read_bytes())==h
 name=baseline['name'];version=baseline['version'];assert all(x not in name+version for x in '/\\:')
 target=m/'build/test-delivery'/f'{name}-{version}-{game_build.rsplit(".",1)[1]}-DMM.zip';target.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  for n,data in entries.items():z.writestr(n,data)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None and set(z.namelist())==set(entries)
  assert all(z.read(n)==v for n,v in entries.items())
 digest=sha(target.read_bytes());target.with_suffix('.zip.sha256').write_text(f'{digest}  {target.name}\n',encoding='utf8')
 save(m/'research/pinyin-release/TEST-DELIVERY.json',{'package':str(target.relative_to(m)),'sha256':digest,'entries':baseline['entries'],'status':record['status'],'game_files_written':False})
 print(json.dumps({'package':str(target),'sha256':digest,'status':'test only'},ensure_ascii=True))

def package_resource_baseline(record_arg):
 """Package a hash-checked resource baseline without running the ASI release loop."""
 record_path=(ROOT/record_arg).resolve()
 assert record_path.is_relative_to((ROOT/'mods').resolve()) and record_path.name=='BUILD.json'
 baseline=record_path.parent;m=baseline.parent.parent
 assert m.parent==(ROOT/'mods').resolve() and baseline.parent.name=='build'
 record=json.loads(record_path.read_text('utf8'));assert record['game_files_written'] is False
 assert record['status']=='local_structure_checks_passed_game_acceptance_pending'
 entries={}
 for n,h in record['entries'].items():
  p=(baseline/n).resolve();assert p.is_relative_to(baseline)
  b=p.read_bytes();assert sha(b)==h;entries[n]=b
 assert {str(p.relative_to(baseline)).replace('\\','/') for p in baseline.rglob('*') if p.is_file() and p!=record_path}==set(entries)
 if record.get('kind') in ('unified_runtime_pack','unified_runtime_root_asi'):
  assert m.name=='比吉奥内模型替换'
  assert not any(n.lower().endswith('.zip') for n in entries)
  assert all(not n.startswith(('/', '\\')) and '..' not in Path(n).parts for n in entries)
  if record['kind']=='unified_runtime_root_asi':
   assert {n for n in entries if not n.startswith('Resources/')}=={'安装说明.txt','BiJiAoNeiTiHuan.asi'}
   assert entries['BiJiAoNeiTiHuan.asi'][:2]==b'MZ'
  else:
   assert {n for n in entries if not n.startswith('Resources/')}=={'dmm_pack.json','安装说明.txt','Plugin/BiJiAoNeiTiHuan.asi'}
   assert entries['Plugin/BiJiAoNeiTiHuan.asi'][:2]==b'MZ'
   assert json.loads(entries['dmm_pack.json'])['title']==record['name']
  manifest=json.loads(entries['Resources/manifest.json'])
  expected_resources=record.get('resource_count',53)
  assert expected_resources in (49,51,53,55)
  assert manifest['files_root']=='files' and manifest['file_count']==len(manifest['files'])==expected_resources
  assert not any(n.lower().endswith(('.asi','.ini')) for n in entries if n.startswith('Resources/'))
  assert not any(n.startswith(('Resources/files/character/appearance/','Resources/files/character/descriptors/conditionalpartprefab/')) for n in entries)
  assert {'Resources/files/'+e['path'] for e in manifest['files']}=={n for n in entries if n.startswith('Resources/files/')}
  assert all(sha(entries['Resources/files/'+e['path']])==e['sha256'] for e in manifest['files'])
 else:
  manifest=json.loads(entries['manifest.json']);assert manifest['files_root']=='files'
  prefixes=manifest['new_paths'];assert prefixes==record.get('new_path_prefixes',[])
  if prefixes:
   # Explicit private namespace support; existing resource-only baselines remain unchanged.
   assert m.name=='比吉奥内模型替换'
   allowed_prefix_sets=[
    ['character/bin__/prefab/bijiaoneitihuan/','character/model/bijiaoneitihuan/','character/modelproperty/bijiaoneitihuan/'],
    ['character/bin__/prefab/bijiaoneitihuan/','character/modelproperty/bijiaoneitihuan/','0009/character/model/bijiaoneitihuan/',
     'character/descriptors/conditionalpartprefab/conditionalpartprefab_bijiaoneitihuan.xml'],
    ['character/bin__/prefab/1_pc/01_phm/armor/9_upperbody/','character/descriptors/conditionalpartprefab/',
     'character/model/2_mon/cd_m0001_00_twofeet/cd_m0001_00_skullknight/',
     'character/modelproperty/2_mon/cd_m0001_00_twofeet/cd_m0001_00_skullknight/']]
   assert prefixes in allowed_prefix_sets
   private={n[6:] for n in entries if n.startswith('files/') and any(n[6:].startswith(p) for p in prefixes)}
   assert private==set(record['new_resource_paths']) and private
   if record.get('sibling_routing'):
    vanilla={e['path']:e for e in json.loads((m/'research/asset-index.json').read_text('utf8'))}
    assert private.isdisjoint(vanilla)
    for e in record['sibling_routing']:
     assert e['path'] in private and e['sibling'] in vanilla
     assert Path(e['path']).parent==Path(e['sibling']).parent
     assert Path(vanilla[e['sibling']]['paz_file']).parent.name==e['owner']=='0009'
  assert manifest['file_count']==len(manifest['files'])
  assert {'files/'+x['path'] for x in manifest['files']}=={n for n in entries if n.startswith('files/')}
  assert all(sha(entries['files/'+x['path']])==x['sha256'] for x in manifest['files'])
  for n in entries:
   if n.lower().endswith('.ini'):assert n[:-4]+'.asi' in entries
 name=record['name'];version=record['version'];assert all(x not in name+version for x in '/\\:')
 assert any('\u4e00'<=c<='\u9fff' for c in name)
 target=m/'dist'/f'{name}-{version}-2850-DMM.zip';target.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(entries.items()):
   info=zipfile.ZipInfo(n,date_time=(2026,9,14,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None and set(z.namelist())==set(entries)
  assert all(z.read(n)==b for n,b in entries.items())
 digest=sha(target.read_bytes());check=target.with_suffix('.zip.sha256')
 check.write_text(f'{digest}  {target.name}\n',encoding='utf8')
 assert check.read_text('utf8').split()[0]==sha(target.read_bytes())
 report={'package':str(target.relative_to(m)),'sha256':digest,'status':record['status'],'entries':record['entries'],'baseline_sha256':sha(record_path.read_bytes()),'game_files_written':False}
 save(m/'research/pinyin-release/RESOURCE-DELIVERY.json',report)
 keep={target.resolve(),check.resolve()};deleted=[]
 for p in list((m/'dist').rglob('*')):
  resolved=p.resolve();assert resolved.is_relative_to((m/'dist').resolve())
  if p.is_file() and resolved not in keep and (p.name.endswith('.zip') or p.name.endswith('.zip.sha256')):
   deleted.append(str(p.relative_to(m)));p.unlink()
 save(m/'research/pinyin-release/RESOURCE-CLEANUP.json',{'deleted':deleted,'verified_current_sha256':digest})
 print(json.dumps({'package':str(target),'sha256':digest,'files':len(entries),'status':record['status']},ensure_ascii=True))

def promote_verified_test(folder):
 """Promote an explicitly accepted test; only release instructions may differ."""
 m=(ROOT/'mods'/folder).resolve();assert m.parent==(ROOT/'mods').resolve()
 receipt=json.loads((m/'research/pinyin-release/TEST-DELIVERY.json').read_text('utf8'))
 source=(m/receipt['package']).resolve();assert source.is_relative_to(m) and sha(source.read_bytes())==receipt['sha256']
 baseline=json.loads((m/'build/pinyin-release/INPUT.json').read_text('utf8'))
 version=baseline['version'];name=baseline['name'];assert not any(c in version+name for c in '/\\:')
 release=m/'research'/('release-'+version)
 accepted=json.loads((release/'ACCEPTANCE.json').read_text('utf8'))
 assert accepted['status'] in ('user accepted','user authorized configuration release') and accepted['version']==version and accepted['tested_package_sha256']==receipt['sha256']
 with zipfile.ZipFile(source) as z:
  assert z.testzip() is None
  entries={n:z.read(n) for n in z.namelist()}
 assert {n:sha(data) for n,data in entries.items()}==receipt['entries']==baseline['entries']
 asis=[n for n in entries if n.endswith('.asi')];assert len(asis)==1
 assert all(n==asis[0][:-4]+'.ini' for n in entries if n.endswith('.ini'))
 original=dict(entries);entries['使用说明.txt']=(release/'使用说明.txt').read_bytes()
 target=m/'dist'/source.name;target.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  for n,data in entries.items():z.writestr(n,data)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None and set(z.namelist())==set(entries)
  assert all(z.read(n)==data for n,data in entries.items())
  assert all(z.read(n)==data for n,data in original.items() if n!='使用说明.txt')
 digest=sha(target.read_bytes());check=target.with_suffix('.zip.sha256')
 check.write_text(f'{digest}  {target.name}\n',encoding='utf8')
 assert check.read_text('utf8').split()[0]==sha(target.read_bytes())
 save(release/'DELIVERY.json',{'status':'release','package':str(target.relative_to(m)),'sha256':digest,
   'accepted_test_sha256':receipt['sha256'],'runtime_config_resources_unchanged':True,
   'entries':{n:sha(data) for n,data in entries.items()},'game_files_written':False})
 print(json.dumps({'package':str(target),'sha256':digest,'status':'release'},ensure_ascii=True))

def package_semantic_json(record_arg):
 """Package a locally validated semantic rule; no ASI required for JSON mods."""
 record_path=(ROOT/record_arg).resolve()
 assert record_path.is_relative_to(ROOT/'mods') and record_path.name=='BUILD.json'
 record=json.loads(record_path.read_text('utf8'));m=record_path.parent.parent.parent
 assert m.parent==ROOT/'mods' and record['kind'] in ('semantic-json','guarded-byte-json') and record['game_files_written'] is False
 assert record['status']=='local checks passed; gameplay pending'
 payload=record_path.parent/'payload';assert all(Path(n).name==n and not any(c in n for c in '/\\:') for n in record['entries'])
 entries={n:(payload/n).read_bytes() for n in record['entries']}
 assert all(Path(n).name==n and sha(b)==record['entries'][n] for n,b in entries.items())
 assert set(entries)=={p.name for p in payload.iterdir() if p.is_file()}
 rules=[json.loads(b) for n,b in entries.items() if n.endswith('.json')];assert len(rules)==1
 if record['kind']=='semantic-json':
  assert rules[0]['format']==3 and rules[0]['allow_partial_apply'] is False
  assert rules[0]['modinfo']['baseline_sha256']==record['baseline_sha256']
 else:
  assert m.name=='随机事件' and record['build'] in ('2949','2976')
  assert rules[0]['baseline_sha256']==record['baseline_sha256']
  import importlib.util
  spec=importlib.util.spec_from_file_location('citizen_build',m/'tools/build.py');validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
  evidence=m/f"research/update-{record['build']}"
  body=(evidence/'questinfo.staticinfobody').read_bytes();header=(evidence/'questinfo.staticinfoheader').read_bytes()
  assert sha(body)==record['baseline_sha256'] and sha(header)==record['header_sha256']
  source=json.loads(validator.SOURCE.read_text('utf-8-sig'))
  assert sha(validator.SOURCE.read_bytes())==record['original_sha256']
  rebased,audit,fixture,count=validator.rebase(source,body,header)
  assert rules[0]['patches']==rebased['patches'] and audit==record['records'] and sha(fixture)==record['patched_sha256']
 name,version,build=record['name'],record['version'],record['build'];assert not any(c in name+version+build for c in '/\\:')
 target=ROOT/'安装包'/f'{name}-{version}-{build}-DMM.zip';target.parent.mkdir(exist_ok=True)
 pending=target.with_suffix('.zip.pending')
 with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in entries.items():z.writestr(n,b)
 with zipfile.ZipFile(pending) as z:
  assert z.testzip() is None and set(z.namelist())==set(entries) and all(z.read(n)==b for n,b in entries.items())
 pending.replace(target)
 digest=sha(target.read_bytes());check=target.with_suffix('.zip.sha256');check.write_text(f'{digest}  {target.name}\n',encoding='utf8')
 assert check.read_text('utf8').split()[0]==sha(target.read_bytes())
 save(m/f'research/update-{build}/DELIVERY.json',{'package':str(target.relative_to(ROOT)),'sha256':digest,'entries':record['entries'],'gameplay_verified':False,'game_files_written':False})
 removed=[]
 for folder in (m/'dist',target.parent):
  if not folder.is_dir():continue
  for p in list(folder.iterdir()):
   if p in (target,check) or not p.is_file() or not p.name.endswith(('.zip','.zip.sha256')):continue
   if folder==target.parent and not p.name.startswith(name+'-'):continue
   assert p.resolve().is_relative_to(folder.resolve())
   removed.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p.read_bytes())});p.unlink()
 save(m/f'research/update-{build}/CLEANUP.json',removed)
 print(json.dumps({'package':str(target),'sha256':digest},ensure_ascii=True))

if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser();group=parser.add_mutually_exclusive_group();group.add_argument('--test-mod');group.add_argument('--mod');group.add_argument('--resource-build');group.add_argument('--promote-test-mod');group.add_argument('--semantic-json-build');group.add_argument('--update-2944',choices=['prepare','release']);group.add_argument('--update-2949',choices=['prepare','release']);group.add_argument('--repair-2944',action='store_true');group.add_argument('--feedback2-2944',action='store_true');group.add_argument('--feedback2-init-2944',action='store_true');group.add_argument('--feedback3-2944',action='store_true');group.add_argument('--horse-stamina',action='store_true');args=parser.parse_args()
 if args.horse_stamina:
  import sys
  sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
  import release_horse_stamina
  release_horse_stamina.main()
 elif args.feedback3_2944:
  import feedback3_release_2944
  feedback3_release_2944.main()
 elif args.feedback2_init_2944:
  import feedback2_init_release
  feedback2_init_release.main()
 elif args.feedback2_2944:
  import feedback2_release_2944
  feedback2_release_2944.main()
 elif args.repair_2944:
  import repair_2944
  repair_2944.main()
 elif args.update_2949:
  import release_2949
  getattr(release_2949,args.update_2949)()
 elif args.update_2944:
  import release_2944
  getattr(release_2944,args.update_2944)()
 elif args.semantic_json_build:package_semantic_json(args.semantic_json_build)
 elif args.promote_test_mod:promote_verified_test(args.promote_test_mod)
 elif args.resource_build:package_resource_baseline(args.resource_build)
 elif args.test_mod:package_verified_test(args.test_mod)
 else:main(args.mod)
