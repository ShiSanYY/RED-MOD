"""Rebuild and verify the complete experimental FanZhao package; never deploy."""
from pathlib import Path
import sys,json,hashlib,zipfile,subprocess,shutil
sys.dont_write_bytecode=True
import build_two_attempts as graph
b=graph.b;MOD=b.MOD;ROOT=b.ROOT;OUT=MOD/'build/restore-0.2.3';PAYLOAD=OUT/'payload'
def sha(data):return hashlib.sha256(data).hexdigest()
def run(script):
 result=subprocess.run([sys.executable,str(MOD/'tools'/script)],cwd=ROOT,capture_output=True)
 (OUT/(script+'.log')).write_bytes(result.stdout+result.stderr)
 if result.returncode:raise RuntimeError(script+'\n'+(result.stdout+result.stderr).decode('utf8','replace')[-3000:])
 print(script,'PASS',flush=True)

raw,edits=graph.build_chart(b.source('basic_upper_interactive.paac'))
table,table_edits=b.build_interactions(b.source('interactioninfo.staticinfobody'),b.source('interactioninfo.staticinfoheader'))
resources={b.CHART:raw,b.TABLE:table}
for path,data in resources.items():
 dest=PAYLOAD/'Resources/files'/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
rejected=[]
for label,fn in (
 ('changed chart',lambda:graph.build_chart(b.source('basic_upper_interactive.paac')[:-1]+b'\xff')),
 ('truncated chart',lambda:graph.build_chart(b.source('basic_upper_interactive.paac')[:-1])),
 ('changed interactions',lambda:b.build_interactions(b'\xff'+table[1:],b.source('interactioninfo.staticinfoheader'))),
 ('truncated header',lambda:b.build_interactions(b.source('interactioninfo.staticinfobody'),b.source('interactioninfo.staticinfoheader')[:-1]))):
 try:fn()
 except ValueError:rejected.append(label)
 else:raise ValueError('Failed negative check: '+label)
run('verify_two_attempts.py');run('verify_scope_evidence.py');run('build_random_asi.py')
native=json.loads((OUT/'NATIVE-BUILD.json').read_text('utf8'))
assert native['integrated'] and not native['short_pickup_animation']
asi=(OUT/'FanZhao.asi').read_bytes();assert sha(asi)==native['asi_sha256']
for name,digest in native['sources'].items():assert sha((MOD/'src'/name).read_bytes())==digest
audit=json.loads((MOD/'research/RANDOM-HOOK-AUDIT.json').read_text('utf8'))
assert not audit['known_overlap'] and len(audit['checked_existing_hooks'])>=53 and len(audit['native_request_entries'])==4
assert native['native_guard_bytes']==audit['native_request_entries']

files=[{'path':path,'package_group':'0010' if path==b.CHART else '0008','format':Path(path).suffix[1:],
        'size':len(data),'sha256':sha(data)} for path,data in resources.items()]
manifest={'format':'v1','schema_version':1,'kind':'mesh_loose_mod','game':'Crimson Desert',
 'name':'翻找废案恢复（测试）','version':'0.2.3','description':'成功起身动画期间领取尸体物品；继续播放原起身动作，不追加短拾取。失败与手动退出不领取，实际到账待验收。',
 'files_root':'files','files_dir':'files','manager_targets':['dmm'],'new_paths':[],
 'game_build':'1.0.0.2976','file_count':2,'files':files}
notices=(ROOT/'mods/取消收武器警惕状态/src/game-2976/third_party_notices.hpp').read_text('utf8').split('R"NOTICES(',1)[1].split(')NOTICES"',1)[0]
entries={'FanZhao.asi':asi,'Resources/manifest.json':json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf8'),
 '使用说明.txt':(MOD/'research/恢复测试说明.md').read_bytes(),'第三方许可.txt':notices.encode('utf8'),
 **{'Resources/files/'+path:data for path,data in resources.items()}}
for name,data in entries.items():
 path=PAYLOAD/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
delivery=ROOT/'安装包';checked=[];conflicts=[]
for archive in delivery.glob('*.zip'):
 if archive.name.startswith(('尸体搜索恢复-','翻找废案恢复-')):continue
 checked.append(archive.name)
 with zipfile.ZipFile(archive) as z:
  for name in z.namelist():
   if name.lower() in {('resources/files/'+p).lower() for p in resources}:conflicts.append([archive.name,name])
   if name.lower().endswith('.json'):
    data=json.loads(z.read(name))
    if isinstance(data,dict):
     for patch in data.get('patches',[]):
      if patch.get('game_file','').lower() in {p.lower() for p in resources}:conflicts.append([archive.name,patch['game_file']])
assert not conflicts,conflicts
package=delivery/'翻找废案恢复-0.2.3-2976-测试-DMM.zip'
temporary=OUT/'FanZhao-package.zip.tmp'
with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,data in sorted(entries.items()):z.writestr(name,data)
with zipfile.ZipFile(temporary) as z:
 assert z.testzip() is None and set(z.namelist())==set(entries)
 assert [n for n in z.namelist() if n.endswith('.asi')]==['FanZhao.asi']
 for name,data in entries.items():assert z.read(name)==data
 for name in z.namelist():
  if name.endswith('.ini'):assert name[:-4]+'.asi' in z.namelist()
digest=sha(temporary.read_bytes());shutil.copyfile(temporary,package)
assert sha(package.read_bytes())==digest
sidecar=package.with_suffix('.zip.sha256');sidecar.write_text(digest+'  '+package.name+'\n',encoding='utf8')
assert sidecar.read_text('utf8').split()[0]==digest

# Remove only this Mod's superseded delivery archives after validating the new one.
removed=[]
old_archives=list(delivery.glob('尸体搜索恢复-*.zip'))+list(delivery.glob('翻找废案恢复-*.zip'))
old_archives += list((MOD/'dist').glob('*.zip'))+list((MOD/'build').rglob('*DMM.zip'))
for old in dict.fromkeys(old_archives):
 if old.resolve()==package.resolve():continue
 resolved=old.resolve()
 assert resolved.is_relative_to(ROOT.resolve()) and (resolved.is_relative_to(MOD.resolve()) or resolved.parent==delivery.resolve())
 for path in (old,old.with_suffix('.zip.sha256')):
  if path.exists():removed.append(str(path));path.unlink()
temporary.unlink()
report={'name':'翻找废案恢复','asi':'FanZhao.asi','version':'0.2.3','game_build':2976,
 'package':str(package),'package_sha256':digest,'entries':{n:sha(d) for n,d in entries.items()},
 'baseline_sha256':b.BASELINES,'chart_edits':edits,'interaction_edits':table_edits,'rejected_inputs':rejected,
 'native_build':native,'graph_verification':json.loads((OUT/'GRAPH-VERIFICATION.json').read_text('utf8')),
 'compatibility_audit_sha256':sha((MOD/'research/RANDOM-HOOK-AUDIT.json').read_bytes()),
 'checked_delivery_packages':checked,'resource_conflicts':conflicts,'removed_old_deliveries':removed,
 'zip_crc_sha_and_ini_pairing':True,'game_loaded':False,'gameplay_verified':False,
 'diagnostic_only':False,'known_failure_fixed_offline':True,'scope_evidence':json.loads((OUT/'SCOPE-EVIDENCE.json').read_text('utf8')),
 'compatibility_scope':'PID26876 fresh read-only 53-entry audit and exact installed FanZhao 0.2.2 hook recognition; no overlaps. Third-party CrimsonRoute hash recorded, internals not fully audited. Same leaf hook, new combination pending.',
 'unverified':['new ASI initialization in game','delivery during successful get-up and normal release','actual inventory acknowledgement',
 'empty corpse loop in game','interruption/cancellation combined behavior','other protagonists and performance'],
 'source_game_files_written':False,'game_process_written_by_tools':False}
(OUT/'VERIFICATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
snapshot=OUT/'source-snapshot';snapshot.mkdir(exist_ok=True)
for folder in ('src','tools','tests'):
 for path in (MOD/folder).iterdir():
  if path.is_file():
   dest=snapshot/folder/path.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(path,dest)
print(json.dumps({'package':str(package),'sha256':digest,'asi_sha256':sha(asi),'removed_old_packages':len(removed)},ensure_ascii=False))
