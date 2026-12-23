"""Build isolated horse addition; never deploy or rewrite historical tests."""
from pathlib import Path
import sys,json,hashlib,shutil
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON
SRC=MOD/'src/horse-stamina-1.0.8';OUT=MOD/'build/horse-stamina-1.0.8';TESTS=MOD/'tests/horse-stamina-1.0.8'
def compile_test(name,extra=()):
 dep=COMMON/'survival'
 run(flags(dep,SRC)+['-UNDEBUG',TESTS/(name+'.cpp'),*extra,dep/'hook.obj',COMMON/'zydis.obj','-lbcrypt','-o',OUT/(name+'.exe')],OUT,'compile-'+name)
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 if '--reader' in sys.argv:
  compile_test('horse_live_reader');return
 names=['resource_policy_tests','controlled_actor_tests','hook_tests','protection_tests','runtime_config_tests','startup_retry_tests','near_allocator_tests','horse_resource_tests']
 for name in names:
  extra=[MOD/'tests/game-2850'/('hook_fixture.S' if name=='hook_tests' else 'protection_fixture.S')] if name in ('hook_tests','protection_tests') else []
  if name in ('runtime_config_tests','horse_resource_tests'):extra+=['-municode']
  compile_test(name,extra)
  args=[OUT/(name+'.exe')]
  if name=='runtime_config_tests':args+=[OUT/'test-settings.ini']
  if name=='horse_resource_tests':args+=[MOD/'research/horse-stamina/production-reader-memory.txt',MOD/'research/horse-stamina/production-reader-identity.txt']
  print(run(args,OUT,'run-'+name),flush=True)
 dep=COMMON/'survival';asi=OUT/'ShengCunHeLengQue.asi'
 run(flags(dep,SRC)+['-DSURVIVAL_DMM','-shared',SRC/'dmm_bootstrap.cpp',SRC/'dmm_resources.cpp',SRC/'dmm_protection.cpp',dep/'hook.obj',COMMON/'zydis.obj','-lbcrypt','-luser32','-o',asi],OUT,'compile-asi')
 for host,code in [('load_host.exe',3),('CrimsonDesert.exe',10)]:
  shutil.copyfile(COMMON/'load_host.exe',OUT/host)
  print(run([OUT/host,asi,'CrimsonSurvivalInitializationResult',code],OUT,'reject-'+host))
 (OUT/'BUILD.json').write_text(json.dumps({'version':'1.0.8','game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'regressions':names,'gameplay_verified':False,'deployed':False,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in SRC.iterdir() if p.is_file()}},indent=2),encoding='utf8')
if __name__=='__main__':main()
