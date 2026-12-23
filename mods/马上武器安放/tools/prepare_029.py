from pathlib import Path
import json,hashlib,shutil
M=Path(__file__).resolve().parents[1];O=M/'build/0.2.9';R=M/'research/waist-hide-0.2.9'
assert not (O/'SEALED.json').exists()
R.mkdir(exist_ok=True);O.mkdir(exist_ok=True)
for name in ('src/runtime.cpp','tools/build.py','tools/replay_live.py'):
 p=M/name;p.write_text(p.read_text('utf8').replace('0.2.8','0.2.9'),encoding='utf8')
shutil.copytree(M/'build/0.2.8/Resources',O/'Resources',dirs_exist_ok=True)
p=O/'Resources/manifest.json';data=json.loads(p.read_text('utf8'));data['version']='0.2.9'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for row in data['files']:assert sha(O/'Resources/files'/row['path'])==row['sha256']
p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
(R/'RESOURCE-PATCH.json').write_text(json.dumps({'files':data['files'],'all_four_resources_identical_to_0_2_8':True,'gameplay_verified':False},indent=2),encoding='utf8')
old=M/'research/fade-failure-0.2.8/LIVE-STATE.json';live=json.loads(old.read_text('utf8'))
evidence={'pid':live['pid'],'source':str(old.relative_to(M)),'source_sha256':sha(old),
 'historical_rows':[a for a in live['attachments'] if a['name'] in ('CD_MainWeapon_Sword_R','CD_MainWeapon_Sword_IN_R')],
 'current_game_running':False,'current_live_audit':'No process found; last actual loaded-module evidence PID24060 retained in compatibility/LIVE-AUDIT.json',
 'new_hooks':[],'new_instance_fields':'Main sword/sheath component+0xf4, native setter 2cbb2d0 already used; no slot/socket/transform writes'}
(R/'EVIDENCE.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')
preserved={}
for name in ('mount_policy.hpp','bone_follow.hpp','draw_fade.hpp','transition_ease.hpp','native_api.hpp'):
 assert sha(M/'src'/name)==sha(M/'build/0.2.8/source/src'/name);preserved[name]=sha(M/'src'/name)
assert sha(M/'MaShangWuQiAnFang.ini')==sha(M/'build/0.2.8/source/MaShangWuQiAnFang.ini')
(R/'PRESERVED.json').write_text(json.dumps(preserved,indent=2),encoding='utf8')
print('Prepared 0.2.9; accepted placement and 0.2.8 fade/easing/native helpers unchanged')
