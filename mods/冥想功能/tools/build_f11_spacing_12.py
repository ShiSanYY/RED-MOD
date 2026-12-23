"""Build F11 preview-selected geometry and existing compatibility suites locally."""
from pathlib import Path
import sys,json,shutil
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import flags,run,COMMON,ZIG,sha
from prepare_dependency import prepare
SRC=MOD/'src/f11-spacing-1.7.12';OUT=MOD/'build/f11-spacing-1.7.12';OUT.mkdir(exist_ok=True)
assert not (OUT/'SEALED.json').exists()
DEP=OUT/'dependency';prepare(ROOT/'mods/无限生存与风雨项链零冷却/vendor/safetyhook-0.6.9',DEP)
run([x for x in flags(DEP) if x!='-Werror']+['-c',DEP/'safetyhook.cpp','-o',DEP/'hook.obj'],OUT,'hook-compile')
shutil.copyfile(COMMON/'zydis.obj',OUT/'zydis.obj');objects=[DEP/'hook.obj',OUT/'zydis.obj']
shutil.copyfile(MOD/'build/speed-effects-2850/entity_guards.hpp',OUT/'entity_guards.hpp')
f=flags(DEP,SRC)+['-I',OUT,'-DMEDITATION_NPC_FACTOR=15']
asi=OUT/'MingXiang.asi'
run(f+['-shared',SRC/'release_runtime.cpp',SRC/'sequence_npc_scale_thunk.S',*objects,'-lbcrypt','-luser32','-o',asi],OUT,'asi-compile')
checks=[]
def test(label,files,extra=()):
 exe=OUT/(label+'.exe')
 run(f+['-DSEQUENCE_WEATHER_NATIVE','-DSEQUENCE_EQUIPMENT_V9',*extra,*files,*objects,'-lbcrypt','-luser32','-o',exe],OUT,label+'-compile')
 result=run([exe],OUT,label,60);checks.append({'name':label,'output':result,'passed':True})
test('shared_entry',[MOD/'tests/actions-merged/shared_entry_tests.cpp'])
test('direct_sit',[MOD/'tests/direct_sit_tests.cpp'])
test('native_input',[MOD/'tests/game-2850/native_input_tests.cpp'])
test('sheathed_layout',[MOD/'tests/f10-right/layout_tests.cpp'])
test('sheathed_session',[MOD/'tests/f10-right/session_tests.cpp'])
test('preview_session',[MOD/'tests/f11-preview/session_tests.cpp'])
test('smooth_window',[MOD/'tests/f10-transition/smooth_window_tests.cpp'])
test('allocator',[ROOT/'mods/无限生存与风雨项链零冷却/tests/game-2850/near_allocator_tests.cpp'])
test('environment_8x',[MOD/'tests/speed_environment_adapter_tests.cpp',MOD/'tests/game-2850/environment_clock_fixture.S'],['-mavx'])
test('leaf_filter',[MOD/'tests/f10-transition/leaf_filter_tests.cpp'])
test('hook_chain',[MOD/'tests/firearm-compat/hook_chain_tests.cpp'])
test('boundary_vtable',[MOD/'tests/firearm-compat/boundary_vtable_tests.cpp'])
# Keep the established campfire wiring check; merged runtime has one extra, intentionally fire-free submit.
wiring=(MOD/'tools/test_release_campfire_wiring.py').read_text('utf8').replace("runtime.count('trial::submit(') == 1","runtime.count('trial::submit(') == 2")
(OUT/'test_campfire_wiring.py').write_text(wiring,encoding='utf8')
run([sys.executable,OUT/'test_campfire_wiring.py',SRC,OUT,ZIG],OUT,'campfire-wiring');checks.append({'name':'campfire-wiring','passed':True})
for p in [*(MOD/'tests/campfire-2850').glob('*_tests.cpp'),MOD/'tests/f11-spacing-12/weapon_rotation_tests.cpp']:
 if p.name=='campfire_player_context_tests.cpp':p=MOD/'tests/f11-layout'/p.name
 test(p.stem,[p])
for name in ['meditation_controls','dance_rotation','configured_input','repeatable_runtime','meditation_day_clock','meditation_world_time','prepared_sit_pair','native_clip_boundary','native_clip_clock','sequence_ready_claim','meditation_npc_speed','sequence_request','sequence_menu_return']:
 extras=['-DTRIAL_REAL_HOOK'];files=[MOD/f'tests/game-2850/{name}_tests.cpp']
 if name=='meditation_npc_speed':extras+=['-mavx'];files += [MOD/'tests/game-2850/npc_scale_canary.S',SRC/'sequence_npc_scale_thunk.S']
 if name=='dance_rotation':files=[MOD/'tests/f11-blue/dance_rotation_tests.cpp']
 test(name,files,extras)
# Reuse native stage and menu ownership fixtures with every action name.
fixture=OUT/'fixtures';fixture.mkdir(exist_ok=True)
shutil.copyfile(MOD/'tests/game-2850/sequence_lifecycle_tests.cpp',fixture/'sequence_lifecycle_tests.cpp')
s=(MOD/'tests/game-2850/sequence_menu_return_tests.cpp').read_text('utf8')
s=s.replace('#include <thread>','#include <thread>\n#include "action_catalog.hpp"')
needle='int main(){if(lifecycle_fixture_main())return 1;try{';assert s.count(needle)==1
s=s.replace(needle,needle+'''
    for(auto d:actions::definitions){auto m=menu_fixture();std::array<char,48> name{};std::memcpy(name.data(),d.verified_name.data(),d.verified_name.size());m.put(chars,name);
        Record owned{};require(stage(m,base,callback,owned,false),"action stage rejected");mr::Scope scope{};
        require(mr::make_scope(m,base,stage_object,0x17c,owned,scope),"action menu scope refused");
        require(mr::suppress(m,base,scope,0x17c,owned,base+0x8de028c,menu_event,1),"action menu reopen not suppressed");
        require(!mr::suppress(m,base,scope,0x17d,owned,base+0x8de028c,menu_event,1),"foreign action suppressed");}
''')
(fixture/'merged_menu_tests.cpp').write_text(s,encoding='utf8')
test('all_actions_menu',[fixture/'merged_menu_tests.cpp'])
for name in ['load_host.exe','CrimsonDesert.exe']:
 shutil.copyfile(COMMON/'load_host.exe',OUT/name)
 run([OUT/name,asi,'CrimsonMeditationInitializationResult',5],OUT,'reject-'+name,30)
record={'version':'1.7.12','asi_sha256':sha(asi),'source':str(SRC.relative_to(MOD)),
 'source_hashes':{str(p.relative_to(SRC)):sha(p) for p in SRC.rglob('*') if p.is_file()},
 'checks':checks,'host_rejection_passed':True,'dependency':json.loads((DEP/'PATCH.json').read_text()),
 'gameplay_verified':False,'deployed':False}
run([sys.executable,MOD/'tools/test_f11_spacing_12_context.py'],OUT,'equipment-context-wiring')
checks.append({'name':'equipment-context-wiring','passed':True})
(OUT/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print('MERGED BUILD PASSED',len(checks),'suites',flush=True)
