"""Current isolated meditation build and existing behavior/ABI regressions."""
from pathlib import Path
import sys,json,re,shutil,hashlib
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON,ZIG

def main():
 src=MOD/'src/game-2944';out=MOD/'build/game-2944';tests=out/'tests'
 out.mkdir(parents=True,exist_ok=True);tests.mkdir(exist_ok=True)
 runtime=(src/'sequence_full_trial_runtime.cpp').read_text('utf8')
 for value in re.findall(r'code\(0x[0-9a-fA-F]+,"([0-9a-fA-F]+)"\)',runtime):assert len(value)==64, 'runtime code() requires exactly 32 bytes'
 mapping=json.loads((ROOT/'research/update-2944/relocation-evidence.json').read_text('utf8'))
 for original in (MOD/'tests').rglob('*'):
  if not original.is_file() or original.suffix not in ('.cpp','.hpp','.h','.S','.inl'):continue
  dest=tests/original.relative_to(MOD/'tests');dest.parent.mkdir(parents=True,exist_ok=True)
  text=original.read_text('utf8')
  text=re.sub(r'\b0x([0-9a-fA-F]{5,8})(?=[uUlL]*\b)',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),text)
  text=text.replace('0x31f9','0x321c')
  text=text.replace('engine+0x68','engine+0x60')
  text=text.replace('service+0x8d0','service+0x8d8').replace('environment+0xee0','environment+0xf68').replace('env+0xee0','env+0xf68')
  if original.name=='campfire_player_context_tests.cpp':text=text.replace('tf+0x4e8','tf+0x500').replace('tf+0x528','tf+0x540')
  dest.write_text(text,encoding='utf8')
 dep=MOD/'build/placement-1.7.15/dependency';objects=[dep/'hook.obj',COMMON/'zydis.obj']
 f=flags(dep,src)+['-I',out,'-DMEDITATION_NPC_FACTOR=15']
 asi=out/'MingXiang.asi'
 run(f+['-shared',src/'release_runtime.cpp',src/'sequence_npc_scale_thunk.S',*objects,'-lbcrypt','-luser32','-o',asi],out,'compile-asi')
 checks=[]
 def test(name,paths,extra=()):
  run(f+['-DSEQUENCE_WEATHER_NATIVE','-DSEQUENCE_EQUIPMENT_V9',*extra,*paths,*objects,'-lbcrypt','-luser32','-o',out/(name+'.exe')],out,'compile-'+name)
  result=run([out/(name+'.exe')],out,'run-'+name,60);print(result.strip());checks.append({'name':name,'result':result.strip()})
 for name,path in [('shared_entry','actions-merged/shared_entry_tests.cpp'),('direct_sit','direct_sit_tests.cpp'),('native_input','game-2850/native_input_tests.cpp'),('sheathed_layout','f10-right/layout_tests.cpp'),('sheathed_session','f10-right/session_tests.cpp'),('preview_session','f11-preview/session_tests.cpp'),('smooth_window','f10-transition/smooth_window_tests.cpp'),('leaf_filter','f10-transition/leaf_filter_tests.cpp'),('hook_chain','firearm-compat/hook_chain_tests.cpp'),('boundary_vtable','firearm-compat/boundary_vtable_tests.cpp')]:test(name,[tests/path])
 test('weather_receiver',[tests/'game-2850/meditation_weather_tests.cpp'])
 test('environment_8x',[tests/'speed_environment_adapter_tests.cpp',tests/'game-2850/environment_clock_fixture.S'],['-mavx'])
 for p in [*(tests/'campfire-2850').glob('*_tests.cpp'),tests/'placement-15/weapon_rotation_tests.cpp']:
  if p.name=='campfire_player_context_tests.cpp':p=tests/'f11-layout'/p.name
  test(p.stem,[p])
 for name in ['meditation_controls','dance_rotation','configured_input','repeatable_runtime','meditation_day_clock','meditation_world_time','prepared_sit_pair','native_clip_boundary','native_clip_clock','sequence_ready_claim','meditation_npc_speed','sequence_request','sequence_menu_return']:
  extra=['-DTRIAL_REAL_HOOK'];paths=[tests/f'game-2850/{name}_tests.cpp']
  if name=='meditation_npc_speed':extra+=['-mavx'];paths += [tests/'game-2850/npc_scale_canary.S',src/'sequence_npc_scale_thunk.S']
  if name=='dance_rotation':paths=[tests/'f11-blue/dance_rotation_tests.cpp']
  test(name,paths,extra)
 wiring=(MOD/'tools/test_release_campfire_wiring.py').read_text('utf8').replace("runtime.count('trial::submit(') == 1","runtime.count('trial::submit(') == 2")
 (out/'test_campfire_wiring.py').write_text(wiring,encoding='utf8')
 print(run([sys.executable,out/'test_campfire_wiring.py',src,out,ZIG],out,'campfire-wiring'))
 for host in ['load_host.exe','CrimsonDesert.exe']:
  shutil.copyfile(COMMON/'load_host.exe',out/host)
  print(run([out/host,asi,'CrimsonMeditationInitializationResult',5],out,'reject-'+host))
 (out/'BUILD.json').write_text(json.dumps({'version':'1.7.20','game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'checks':checks,'gameplay_verified':False,'deployed':False},indent=2),encoding='utf8')

if __name__=='__main__':main()
