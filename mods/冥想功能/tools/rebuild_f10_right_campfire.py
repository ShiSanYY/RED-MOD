"""Incremental verification after the user added the campfire distance change."""
from pathlib import Path
import sys,json
M=Path(__file__).resolve().parents[1];R=M.parents[1]
sys.path.insert(0,str(R/'tools/patch-coordination'))
from build_updates import flags,run,sha,COMMON
S=M/'src/f10-right-1.7.1';O=M/'build/f10-right-1.7.1';assert not (O/'SEALED.json').exists()
r=json.loads((O/'BUILD.json').read_text('utf8'))
changed=[n for n,h in r['source_hashes'].items() if sha(S/n)!=h]
assert changed==['campfire_player_context.hpp'],changed
(O/'BUILD-before-campfire-shift.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
f=flags(O/'dependency',S)+['-I',O,'-DMEDITATION_NPC_FACTOR=15'];objects=[O/'dependency/hook.obj',O/'zydis.obj']
run(f+['-shared',S/'release_runtime.cpp',S/'sequence_npc_scale_thunk.S',*objects,'-lbcrypt','-luser32','-o',O/'MingXiang.asi'],O,'asi-compile-campfire-shift')
name='campfire_player_context_tests';exe=O/(name+'.exe')
run(f+[M/'tests/f10-right'/f'{name}.cpp',*objects,'-lbcrypt','-luser32','-o',exe],O,name+'-compile')
result=run([exe],O,name)
for c in r['checks']:
 if c['name']==name:c['output']=result;c['passed']=True
for name in ['load_host.exe','CrimsonDesert.exe']:
 run([O/name,O/'MingXiang.asi','CrimsonMeditationInitializationResult',5],O,'reject-'+name,30)
r['asi_sha256']=sha(O/'MingXiang.asi');r['source_hashes']={str(p.relative_to(S)):sha(p) for p in S.rglob('*') if p.is_file()}
r['incremental_validation']='Only campfire_player_context.hpp changed after 36-suite run; actual placement fixture and both host rejections rerun after rebuilding ASI.'
(O/'BUILD.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
print('Campfire 0.85m rebuild and targeted checks passed')
