"""Build 2944 source and run isolated survival regressions."""
from pathlib import Path
import sys,json,re,hashlib,shutil
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON

def main():
 src=MOD/'src/game-2944';out=MOD/'build/game-2944';tests=MOD/'tests/game-2944'
 out.mkdir(parents=True,exist_ok=True);tests.mkdir(parents=True,exist_ok=True)
 dep=COMMON/'survival';objects=[dep/'hook.obj',COMMON/'zydis.obj']
 mapping=json.loads((ROOT/'research/update-2944/relocation-evidence.json').read_text('utf8'))
 names=['resource_policy_tests','controlled_actor_tests','hook_tests','protection_tests','runtime_config_tests','startup_retry_tests','near_allocator_tests']
 for name in names:
  text=(MOD/'tests/game-2850'/(name+'.cpp')).read_text('utf8')
  text=re.sub(r'\b0x([0-9a-fA-F]{5,8})\b',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),text)
  (tests/(name+'.cpp')).write_text(text,encoding='utf8')
  extra=[MOD/'tests/game-2850'/('hook_fixture.S' if name=='hook_tests' else 'protection_fixture.S')] if name in ['hook_tests','protection_tests'] else []
  if name=='runtime_config_tests':extra+=['-municode']
  run(flags(dep,src)+['-UNDEBUG',tests/(name+'.cpp'),*extra,*objects,'-lbcrypt','-o',out/(name+'.exe')],out,'compile-'+name)
  print(run([out/(name+'.exe')]+([out/'test-settings.ini'] if name=='runtime_config_tests' else []),out,'run-'+name))
 asi=out/'ShengCunHeLengQue.asi'
 run(flags(dep,src)+['-DSURVIVAL_DMM','-shared',src/'dmm_bootstrap.cpp',src/'dmm_resources.cpp',src/'dmm_protection.cpp',*objects,'-lbcrypt','-luser32','-o',asi],out,'compile-asi')
 for host,code in [('load_host.exe',3),('CrimsonDesert.exe',10)]:
  shutil.copyfile(COMMON/'load_host.exe',out/host)
  print(run([out/host,asi,'CrimsonSurvivalInitializationResult',code],out,'reject-'+host))
 (out/'BUILD.json').write_text(json.dumps({'version':'1.0.7','game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'regressions':names,'gameplay_verified':False,'deployed':False},indent=2),encoding='utf8')

if __name__=='__main__':main()
