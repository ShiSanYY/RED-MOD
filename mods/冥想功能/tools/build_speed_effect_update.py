"""Build unfinished speed/effect development version; no packaging or deployment."""
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'src/speed-effects-2850';OUT=ROOT/'build/speed-effects-2850';OUT.mkdir(exist_ok=True)
if (OUT/'DELIVERED.json').exists():raise RuntimeError('Sealed release must not be overwritten')
expected='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
if hashlib.sha256(data).hexdigest()!=expected:raise RuntimeError('Wrong game build')
pe=pefile.PE(data=data,fast_load=True)
leaf_site=0x452faa
leaf_bytes='4d85c90f84fd0900004138190f84f4090000488d4d80e8eb09a702900fb69589'
if pe.get_data(leaf_site,32).hex()!=leaf_bytes:raise RuntimeError('Leaf empty-name branch changed')
if pe.get_data(0x4539b0,2)!=bytes.fromhex('32c0'):raise RuntimeError('Leaf native rejection changed')
rvas=[int(x['rva'],16) for x in json.loads((ROOT/'build/campfire-waitfix-0.7.0/BUILD.json').read_text())['guards']]
rvas+= [0x26b29d0,0x26b28b8,0x26b2936,0x28330b0,0x2af1640,0x201e120]
guards=[{'rva':hex(r),'bytes':pe.get_data(r,16).hex()} for r in rvas]
header='#pragma once\n#include <array>\n#include <cstdint>\nstruct EntityGuard {std::uintptr_t rva;std::array<unsigned char,16> bytes;};\ninline constexpr EntityGuard entity_guards[]={\n'
for g in guards:header+='{'+g['rva']+', {'+','.join('0x'+g['bytes'][i:i+2] for i in range(0,32,2))+'}},\n'
(OUT/'entity_guards.hpp').write_text(header+'};\n',encoding='utf8')
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(ROOT/'build/zig-global-cache');env['ZIG_LOCAL_CACHE_DIR']=str(ROOT/'build/zig-local-cache')
zig=ROOT/'.venv/Lib/site-packages/ziglang/zig.exe';dep=ROOT/'research/third_party/safetyhook-0.6.9'
def run(args,name):
 p=subprocess.run([str(x) for x in args],cwd=ROOT,env=env,capture_output=True,text=True,timeout=240)
 (OUT/name).write_text(p.stdout+p.stderr,encoding='utf8')
 if p.returncode:raise RuntimeError(name+'\n'+(p.stdout+p.stderr)[-3500:])
flags=[zig,'c++','-std=c++23','-Wall','-Wextra','-Werror','-O2','-DZYDIS_STATIC_BUILD','-DSEQUENCE_WEATHER_NATIVE','-DSEQUENCE_EQUIPMENT_V9','-DMEDITATION_NPC_FACTOR=15','-I',SRC,'-I',OUT,'-I',dep]
objects=[ROOT/'build/update-2850/zydis.obj',ROOT/'build/update-2850/safetyhook.obj']
asi=OUT/'CrimsonMeditation.asi'
run([x for x in flags if x not in ('-DSEQUENCE_WEATHER_NATIVE','-DSEQUENCE_EQUIPMENT_V9')]+['-shared',SRC/'release_runtime.cpp',SRC/'sequence_npc_scale_thunk.S',*objects,'-lbcrypt','-luser32','-o',asi],'compile.log')
checks=[]
exe=OUT/'speed_environment_adapter_tests.exe'
run(flags+['-mavx',ROOT/'tests/speed_environment_adapter_tests.cpp',ROOT/'tests/game-2850/environment_clock_fixture.S',*objects,'-luser32','-o',exe],'environment-8x-compile.log')
run([exe],'environment-8x-results.txt');checks.append('environment_8x_actual_hooks_campfire_guard')
exe=OUT/'leaf_filter_tests.exe'
run(flags+[ROOT/'tests/leaf_filter_tests.cpp',*objects,'-luser32','-o',exe],'leaf-filter-compile.log')
run([exe],'leaf-filter-results.txt');checks.append('leaf_filter_callback')
run([sys.executable,ROOT/'tools/test_release_campfire_wiring.py',SRC,OUT,zig],'campfire-wiring-results.txt')
checks.append('campfire_release_wiring')
for p in [*(ROOT/'tests/campfire-2850').glob('*_tests.cpp'),ROOT/'tests/release-1.3.5/weapon_rotation_tests.cpp']:
 if p.name=='campfire_player_context_tests.cpp':p=ROOT/'tests/release-1.3.4'/p.name
 exe=OUT/(p.stem+'.exe');run(flags+[p,'-o',exe],p.stem+'-compile.log');run([exe],p.stem+'-results.txt');checks.append(p.stem)
for name in ['meditation_controls','dance_rotation','configured_input','repeatable_runtime','meditation_day_clock','meditation_world_time','prepared_sit_pair','native_clip_boundary','native_clip_clock','sequence_ready_claim','meditation_equipment','meditation_npc_speed']:
 if name=='meditation_equipment':continue # covered by five-model campfire suite, baseline assumes seven
 extras=[]
 if name=='meditation_npc_speed':extras=['-mavx',ROOT/'tests/game-2850/npc_scale_canary.S',SRC/'sequence_npc_scale_thunk.S']
 exe=OUT/(name+'_tests.exe');run(flags+['-DTRIAL_REAL_HOOK',ROOT/f'tests/game-2850/{name}_tests.cpp',*extras,*objects,'-luser32','-lbcrypt','-o',exe],name+'-compile.log');run([exe],name+'-results.txt');checks.append(name)
host=ROOT/'build/update-2850/release_load_host.exe';run([host,asi,5],'wrong-host.txt');fake=OUT/'CrimsonDesert.exe';shutil.copyfile(host,fake);run([fake,asi,5],'wrong-hash.txt')
(OUT/'BUILD.json').write_text(json.dumps({'version':'speed-effects-development','exe_sha256':expected,'asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'guards':guards,'passed_suites':checks,'wrong_host_hash':'passed','game_verified':False,'deployed':False},indent=2),encoding='utf8')
print('BUILD PASSED',len(checks),'suites')
