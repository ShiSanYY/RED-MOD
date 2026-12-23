"""Build the two active Mods that still read legacy INI names. Project only."""
from pathlib import Path
import sys,shutil,json
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/patch-coordination'))
from build_updates import flags,run,COMMON,sha
M=R/'mods/冥想功能';S=R/'mods/无限生存与风雨项链零冷却'
specs=[(M,'MingXiang','direct-sit-1.6.0','ini-name-1.6.1','CrimsonMeditation.ini','1.6.1'),
 (S,'ShengCunHeLengQue','patch-coordination-1.0.5','ini-name-1.0.6','CrimsonSurvival.ini','1.0.6')]
for mod,name,old,new,legacy,version in specs:
 src=mod/'src'/new;out=mod/'build'/new
 if (out/'BUILD.json').exists():continue
 assert not (out/'SEALED.json').exists()
 if not src.exists():shutil.copytree(mod/'src'/old,src)
 out.mkdir(exist_ok=True)
 for p in src.rglob('*'):
  if p.suffix in ['.cpp','.hpp']:
   t=p.read_text('utf8');u=t.replace('L"'+legacy+'"','L"'+name+'.ini"')
   if u!=t:p.write_text(u,encoding='utf8')
 prior=mod/'build'/old
 shutil.copytree(prior/'dependency',out/'dependency',dirs_exist_ok=True);shutil.copyfile(prior/'zydis.obj',out/'zydis.obj')
 dep=out/'dependency';extra=[]
 if name=='MingXiang':
  shutil.copyfile(prior/'entity_guards.hpp',out/'entity_guards.hpp');extra=['-DMEDITATION_NPC_FACTOR=15','-I',out];entries=['release_runtime.cpp','sequence_npc_scale_thunk.S']
 else:extra=['-DSURVIVAL_DMM'];entries=['dmm_bootstrap.cpp','dmm_resources.cpp','dmm_protection.cpp']
 asi=out/(name+'.asi');objects=[dep/'hook.obj',out/'zydis.obj']
 run(flags(dep,src)+extra+['-shared',*[src/e for e in entries],*objects,'-lbcrypt','-luser32','-o',asi],out,'compile')
 assert (name+'.ini').encode('utf-16le') in asi.read_bytes() and legacy.encode('utf-16le') not in asi.read_bytes()
 symbol='CrimsonMeditationInitializationResult' if name=='MingXiang' else 'CrimsonSurvivalInitializationResult'
 for host,expected in [('load_host.exe',5 if name=='MingXiang' else 3),('CrimsonDesert.exe',5 if name=='MingXiang' else 10)]:
  shutil.copyfile(COMMON/'load_host.exe',out/host);run([out/host,asi,symbol,expected],out,'reject-'+host,30)
 checks=['binary_ini_name','wrong_host','wrong_hash']
 if name=='MingXiang':
  config=out/(name+'.ini');config.write_text('[Meditation]\nEnabled=0\n',encoding='utf8')
  run([out/'load_host.exe',asi,symbol,4],out,'actual_ini_disabled',30)
  config.unlink();checks.append('actual_asi_reads_new_ini_enabled_zero')
 else:
  test=out/'config_test.cpp';test.write_text(r'''
#include "runtime_config.hpp"
#include <fstream>
int main(){
 std::ofstream("ShengCunHeLengQue.ini")<<"[Features]\nInfiniteHealth=0\nInfiniteStamina=0\nInfiniteSpirit=0\nZeroNecklaceCooldown=0\nDrowningProtection=0\nInstantDeathProtection=0\n";
 if(survival::load_config(nullptr)!=0)return 1;
 WritePrivateProfileStringW(L"Features",L"InfiniteSpirit",L"1",L".\\ShengCunHeLengQue.ini");
 if(survival::load_config(nullptr)!=survival::Spirit)return 2;
 return 0;
}
''',encoding='utf8')
  exe=out/'config_test.exe';run(flags(dep,src)+['-DSURVIVAL_DMM',test,'-o',exe],out,'config_compile')
  import subprocess
  p=subprocess.run([exe],cwd=out,capture_output=True);assert p.returncode==0
  (out/'ShengCunHeLengQue.ini').unlink();checks.append('actual_load_config_disabled_and_single_feature')
  for label in ['resource_policy','runtime_config','startup_retry']:
   exe=out/(label+'.exe');run(flags(dep,src)+(['-municode'] if label=='runtime_config' else [])+['-DSURVIVAL_DMM',mod/f'tests/game-2850/{label}_tests.cpp',*objects,'-lbcrypt','-luser32','-o',exe],out,label+'-compile');run([exe]+([out/'mask-fixture.ini'] if label=='runtime_config' else []),out,label,60);checks.append(label)
 record={'version':version,'asi_sha256':sha(asi),'source':str(src.relative_to(mod)),
  'source_hashes':{str(p.relative_to(src)):sha(p) for p in src.rglob('*') if p.is_file()},'checks':checks,
  'prior_functional_build':str(prior.relative_to(mod)),'gameplay_verified':False,'deployed':False}
 (out/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print('Both INI naming builds passed')
