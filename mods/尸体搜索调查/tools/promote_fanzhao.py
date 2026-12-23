"""Promote the user-accepted 0.2.3 bytes and archive maintenance evidence. Never deploy."""
from pathlib import Path
import sys,json,hashlib,zipfile,shutil,os,subprocess,importlib.metadata
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
BASE=MOD/'build/restore-0.2.3';OUT=MOD/'build/accepted-0.2.3-2976'
OUT.mkdir(parents=True,exist_ok=True)
ASI='4dd39cf5e25a4b9950a8bb64d93fe25841682476af9569d3788888b294ae23f8'
TEST_ZIP='cdb02000249ea963d2a06210b4c293ddf52ec67788a09b44a4206b6c4e0ce087'
def sha(data):return hashlib.sha256(data).hexdigest()
def write_json(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
report=json.loads((BASE/'VERIFICATION.json').read_text('utf8'))
assert report['package_sha256']==TEST_ZIP and report['entries']['FanZhao.asi']==ASI
original={n:(BASE/'payload'/n).read_bytes() for n in report['entries']}
assert all(sha(original[n])==h for n,h in report['entries'].items())
old=Path(report['package'])
if old.exists():assert sha(old.read_bytes())==TEST_ZIP
for name,h in report['native_build']['sources'].items():assert sha((MOD/'src'/name).read_bytes())==h
for name,h in report['native_build']['tests'].items():assert sha((MOD/'tests'/name).read_bytes())==h
for n,data in original.items():
 p=OUT/'tested-payload'/n;p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_bytes()==data
 else:p.write_bytes(data)
audit=json.loads((MOD/'research/RANDOM-HOOK-AUDIT.json').read_text('utf8'))
assert not audit['known_overlap'] and len(audit['checked_existing_hooks'])>=53
assert audit['installed_self']['sha256']==ASI
status=next(v for v in audit['initialization_diagnostics'] if v['module']=='FanZhao.asi')
assert status['readonly_getters']['CorpseSearchStatus']==3 and status['sha256']==ASI
logpath=Path(os.environ['TEMP'])/'REDMOD-FanZhao'/f"FanZhao-{audit['pid']}.log"
log=logpath.read_bytes();assert b'ready_0.2.3_build2976_get_up_loot' in log and b'get_up_loot_request_queued' in log
(OUT/logpath.name).write_bytes(log)
shutil.copyfile(MOD/'research/RANDOM-HOOK-AUDIT.json',OUT/'RUNTIME-AUDIT.json')
acceptance={'date':'2026-09-24','user_statement':'成功了  总结所有后续更新可能用到的资料备份  然后打包正式版',
 'version':'0.2.3','build':2976,'tested_zip_sha256':TEST_ZIP,'asi_sha256':ASI,
 'accepted_scope':['user confirms successful corpse search after get-up delivery change','previous user confirms success animation and normal exit'],
 'runtime_pid':audit['pid'],'log_sha256':sha(log),'queued_requests':log.count(b'get_up_loot_request_queued'),
 'inventory_acknowledgement_source':'user confirmation, not inferred from queue log',
 'not_exhaustively_tested':['other protagonists','empty corpse flow','full inventory','combat interruption','arbitrary third-party combinations']}
write_json(OUT/'ACCEPTANCE.json',acceptance)
entries=dict(original);manifest=json.loads(entries['Resources/manifest.json'])
manifest['name']='翻找废案恢复（FanZhao）';manifest['description']='恢复逐部位尸体翻找：身体最多两次成功，成功起身期间领取物品；头手仅查看，空尸体持续失败、R退出，无额外短拾取动画。适配2976。'
entries['Resources/manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf8')
entries['使用说明.txt']=(MOD/'research/正式版使用说明.md').read_bytes()
changed=[n for n in entries if entries[n]!=original[n]]
assert set(changed)=={'Resources/manifest.json','使用说明.txt'}
assert entries['FanZhao.asi']==original['FanZhao.asi']
dest=ROOT/'安装包/翻找废案恢复-0.2.3-2976-DMM.zip'
temp=OUT/'formal.zip.tmp'
with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for n,data in sorted(entries.items()):z.writestr(n,data)
with zipfile.ZipFile(temp) as z:
 assert z.testzip() is None and set(z.namelist())==set(entries)
 for n,data in entries.items():assert z.read(n)==data
 assert [n for n in z.namelist() if n.endswith('.asi')]==['FanZhao.asi']
 for n in z.namelist():
  if n.endswith('.ini'):assert n[:-4]+'.asi' in z.namelist()
digest=sha(temp.read_bytes());shutil.copyfile(temp,dest);assert sha(dest.read_bytes())==digest
dest.with_suffix('.zip.sha256').write_text(digest+'  '+dest.name+'\n',encoding='utf8');temp.unlink()
release={'version':'0.2.3','game_build':2976,'package':str(dest),'package_sha256':digest,
 'entries':{n:sha(d) for n,d in entries.items()},'changed_entries':changed,'recompiled':False,
 'accepted_functional_bytes_unchanged':True,'user_acceptance':'ACCEPTANCE.json','crc_sha_ini_pairing':True,
 'process_or_game_source_written':False,'original_test_report_sha256':sha((BASE/'VERIFICATION.json').read_bytes())}
write_json(OUT/'RELEASE.json',release)
scope=json.loads((MOD/'research/CURRENT-SCOPE.json').read_text('utf8'))
scope.update({'has_items':'first 50/50; after failure next body success; deliver once during successful get-up',
 'award_animation':'user explicitly permits delivery DURING get-up; keep get-up, never play short Search',
 'test_status':'0.2.3 user accepted; same ASI/resources formally packaged; acceptance limits in ACCEPTANCE.json',
 'package':str(dest),'package_sha256':digest,'asi_sha256':ASI})
write_json(MOD/'research/CURRENT-SCOPE.json',scope)
zig=ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
write_json(OUT/'TOOLCHAIN.json',{'python':sys.version,'python_path':sys.executable,
 'zig_path':str(zig),'zig_version':subprocess.check_output([str(zig),'version'],text=True).strip(),'zig_sha256':sha(zig.read_bytes()),
 'generic_runtimes_bundled':False,'reason':'Installed Python/Zig are reproducible external tools; exact native dependency sources and objects are archived.'})
write_json(OUT/'DEPENDENCIES.json',{n:importlib.metadata.version(n) for n in ('ziglang','pefile','capstone','cryptography','lz4')})
# Preserve project-relative paths for recovery, avoiding cache, self-recursion,
# and redundant user-installable archives. No originals are moved or deleted.
backup=OUT/'FanZhao-0.2.3-2976-maintenance-backup.zip';files={}
def include(p):
 p=p.resolve();assert p.is_relative_to(ROOT.resolve())
 if p.is_file():files['workspace/'+p.relative_to(ROOT).as_posix()]=p
for p in MOD.rglob('*'):
 if any(x in ('__pycache__','zig-global','zig-local') for x in p.parts):continue
 if p.suffix in ('.zip','.pyc') or p.name.endswith(('.zip.sha256','.zip.tmp')) or p.name in ('BACKUP-MANIFEST.json','BACKUP-VERIFICATION.json','CLEANUP.json'):continue
 include(p)
for rel in ('AGENTS.md','research/update-2976/HOOK-OVERLAP.json',
 'mods/提灯按需显示/research/update-2976/socket-fix-1.0.10/VERIFICATION.json',
 'mods/马上武器安放/research/public/CDMW-Full/tools/placement_studio/paac_layout.py',
 'mods/冥想功能/research/third_party/crimson-desert-unpacker/python/paz_crypto.py',
 'mods/取消收武器警惕状态/src/game-2976/observer_host.hpp',
 'mods/取消收武器警惕状态/src/game-2976/third_party_notices.hpp',
 'mods/取消收武器警惕状态/tools/capture_alert.py','mods/取消收武器警惕状态/build/patch-coordination-1.0.2/zydis.obj',
 'tools/maintenance/live_conflict_audit.py','tools/patch-coordination/build/load_host.exe',
 'tools/patch-coordination/load_host.cpp','tools/patch-coordination/prepare_dependency.py'):
 p=ROOT/rel;assert p.exists(),rel;include(p)
for n in ('pamt_readonly.py','probe_running_game.py','capture_revival_state.py','probe_playback_clock.py','match_action_name_hashes.py'):
 include(ROOT/'mods/冥想功能/tools'/n)
for p in (ROOT/'mods/取消收武器警惕状态/build/patch-coordination-1.0.2/dependency').iterdir():include(p)
index={n:{'size':p.stat().st_size,'sha256':sha(p.read_bytes())} for n,p in sorted(files.items())}
manifest_backup={'format':1,'files':index,'excluded':['compilation caches','duplicate install ZIPs','generic Python/Zig distributions','whole game installation']}
write_json(OUT/'BACKUP-MANIFEST.json',manifest_backup)
with zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n,p in sorted(files.items()):z.write(p,n)
 z.writestr('BACKUP-MANIFEST.json',(OUT/'BACKUP-MANIFEST.json').read_bytes())
with zipfile.ZipFile(backup) as z:
 assert z.testzip() is None and len(z.namelist())==len(index)+1
 for n,meta in index.items():
  data=z.read(n);assert len(data)==meta['size'] and sha(data)==meta['sha256']
backup_sha=sha(backup.read_bytes());backup.with_suffix('.zip.sha256').write_text(backup_sha+'  '+backup.name+'\n',encoding='utf8')
write_json(OUT/'BACKUP-VERIFICATION.json',{'archive':str(backup),'sha256':backup_sha,'files':len(index),'crc_and_all_hashes_verified':True,'size':backup.stat().st_size})
removed=[]
for p in list((ROOT/'安装包').glob('翻找废案恢复-*.zip'))+list((ROOT/'安装包').glob('尸体搜索恢复-*.zip'))+list((MOD/'dist').glob('*.zip'))+list((MOD/'build').rglob('*DMM.zip')):
 if p.resolve()==dest.resolve():continue
 assert p.resolve().is_relative_to(ROOT.resolve()) and (p.resolve().is_relative_to(MOD.resolve()) or p.parent.resolve()==(ROOT/'安装包').resolve())
 for old in (p,p.with_suffix('.zip.sha256')):
  if old.exists():removed.append(str(old));old.unlink()
write_json(OUT/'CLEANUP.json',{'after_release_and_backup_verified':True,'removed':removed})
print(json.dumps({'formal':str(dest),'sha256':digest,'backup':str(backup),'backup_files':len(index),'backup_sha256':backup_sha,'removed':len(removed)},ensure_ascii=False),flush=True)
