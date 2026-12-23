"""Build and exercise scoped RNG hook in an isolated host; never deploy."""
from pathlib import Path
import sys,json,shutil,hashlib,subprocess,os
import pefile
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/restore-0.2.3';SRC=MOD/'src'
MED=ROOT/'mods/冥想功能';zig=MED/'.venv/Lib/site-packages/ziglang/zig.exe'
dep=MOD/'build/native-dependency';dep.mkdir(parents=True,exist_ok=True)
prior=ROOT/'mods/取消收武器警惕状态/build/patch-coordination-1.0.2/dependency'
for name in ('safetyhook.hpp','hook.obj','Zydis.h'):
 shutil.copyfile(prior/name,dep/name)
shutil.copyfile(prior.parent/'zydis.obj',dep/'zydis.obj')
shutil.copyfile(ROOT/'mods/取消收武器警惕状态/src/game-2976/observer_host.hpp',SRC/'observer_host.hpp')
spec=json.loads((OUT/'GRAPH-SPEC.json').read_text('utf8'));audit=json.loads((MOD/'research/RANDOM-HOOK-AUDIT.json').read_text('utf8'))
entry=bytes.fromhex(audit['entry_hex'])
exe=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(exe).hexdigest()=='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
pe=pefile.PE(data=exe,fast_load=True)
guards={r:pe.get_data(r,32) for r in (0x143b260,0x143b2c0,0x1439060,0x27745f0)}

(SRC/'random_spec.hpp').write_text('#pragma once\nnamespace spec {\n'+
 'inline constexpr unsigned markers[3][4]={{0x83,0x53484353,0x524e4732,0x29760200},{0x83,0x53484353,0x524e4732,0x29760201},{0x83,0x53484353,0x524e4732,0x29760202}};\ninline constexpr auto& marker=markers[0];\n'+
 ''.join(f'inline constexpr unsigned {key}={spec[key]};\n' for key in ('marker_offset','word_bytes','index_count','release_key'))+
 'inline constexpr unsigned char entry[]={'+','.join(hex(x) for x in entry)+'};\n'+
 'struct Guard{unsigned rva;unsigned char bytes[32];};\ninline constexpr Guard native_guards[]={'+','.join('{'+hex(r)+',{'+','.join(hex(x) for x in data)+'}}' for r,data in guards.items())+'};\n}\n',encoding='utf8')
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig-global');env['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig-local')
flags=[zig,'c++','-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',dep,'-I',SRC]
objects=[dep/'hook.obj',dep/'zydis.obj','-lbcrypt']
def run(args,label):
 p=subprocess.run(list(map(str,args)),cwd=ROOT,env=env,capture_output=True,timeout=240)
 (OUT/(label+'.log')).write_bytes(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(label+'\n'+(p.stdout+p.stderr).decode('utf8','replace')[-2400:])
 print(label,p.stdout.decode('utf8','replace'),flush=True)
test=OUT/'random_condition_tests.exe';asi=OUT/'FanZhao.asi'
run(flags+[MOD/'tests/random_condition_tests.cpp',*objects,'-o',test],'compile-test')
run([test],'run-test')
loot_test=OUT/'loot_delivery_tests.exe'
run(flags+[MOD/'tests/loot_delivery_tests.cpp',*objects,'-o',loot_test],'compile-loot-test')
run([loot_test],'run-loot-test')
for name,source_rva in (('native_loot_cache_tests','e4a7ee0'),('native_loot_request_tests','2acd5f0')):
 native_test=OUT/(name+'.exe')
 run(flags+[MOD/'tests'/(name+'.cpp'),'-o',native_test],'compile-'+name)
 run([native_test,MOD/'research/restore-native'/(source_rva+'.bin')],'run-'+name)
run(flags+['-shared',SRC/'random_condition.cpp',*objects,'-o',asi],'compile-asi')
for name in ('load_host.exe','CrimsonDesert.exe'):
 host=OUT/name;shutil.copyfile(ROOT/'tools/patch-coordination/build/load_host.exe',host)
 run([host,asi,'CorpseSearchStatus','2'],'reject-'+name)
(OUT/'NATIVE-BUILD.json').write_text(json.dumps({'asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),
 'hook_rva':'0x360be0','max_covered_bytes':16,'game_build':2976,'isolated_trampoline_test':True,'gameplay_verified':False,
 'dependency_files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dep.iterdir() if p.is_file()},
 'native_guard_bytes':{hex(r):data.hex() for r,data in guards.items()},
 'sources':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in SRC.iterdir() if p.is_file()},
 'tests':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (MOD/'tests').glob('*.cpp')},
 'integrated':True,'short_pickup_animation':False},indent=2),encoding='utf8')
