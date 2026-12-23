"""Build visibility adaptations with coordinated hooks; no packaging/deployment."""
from pathlib import Path
import sys,json,hashlib,shutil
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON

def main(folder_filter=None):
 for folder,name,symbol in [('滑翔弓模型闪现修复','GongMoXingXiuFu','BackBowVisibilityStatus'),('提灯按需显示','TiDengYinCang','LanternVisibilityStatus')]:
  if folder_filter and folder!=folder_filter:continue
  mod=ROOT/'mods'/folder;src=mod/'src/game-2944';out=mod/'build/game-2944';out.mkdir(parents=True,exist_ok=True)
  dep=mod/'build/patch-coordination-1.0.1/dependency'
  assert (dep/'process_patch_guard.hpp').exists()
  objects=[dep/'hook.obj',mod/'build/patch-coordination-1.0.1/zydis.obj']
  tests=mod/'tests/game-2944';tests.mkdir(parents=True,exist_ok=True)
  policy=(mod/'tests/policy_tests.cpp').read_text('utf8')
  if name=='TiDengYinCang':
   # Current visibility runtime has no action replacement; omit the retired
   # action-edit tests rather than compiling against obsolete native guards.
   policy=policy.replace('#include "action_policy.hpp"\n','')
   start=policy.index('struct Def ');end=policy.index('int main()',start)
   policy=policy[:start]+policy[end:]
   start=policy.index('    std::array<Def,4>');end=policy.index('    std::cout',start)
   policy=policy[:start]+policy[end:]
   policy=policy.replace('; exact four action-reference edits; source drift rejection','')
  (tests/'policy_tests.cpp').write_text(policy,encoding='utf8')
  for test in ['policy_tests','reader_host']:
   test_src=(tests if test=='policy_tests' else mod/'tests')/(test+'.cpp')
   run(flags(dep,src)+[test_src,'-o',out/(test+'.exe')],out,'compile-'+test)
  print(run([out/'policy_tests.exe'],out,'policy-regression'))
  if name=='TiDengYinCang':
   run(flags(dep,src)+[mod/'tests/fx_tests.cpp','-o',out/'fx_tests.exe'],out,'compile-fx_tests')
   print(run([out/'fx_tests.exe'],out,'run-fx_tests'))
  asi=out/(name+'.asi')
  run(flags(dep,src)+['-shared',src/'runtime.cpp',*objects,'-lbcrypt','-o',asi],out,'compile-asi')
  for host in ['load_host.exe','CrimsonDesert.exe']:
   shutil.copyfile(COMMON/'load_host.exe',out/host)
   print(run([out/host,asi,symbol,2],out,'reject-'+host,30))
  record={'version':('1.0.5' if name=='TiDengYinCang' else '1.0.2'),'game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'policy_regression':'passed','wrong_host_checks':'passed','gameplay_verified':False,'deployed':False,'status':'fire2 visual-only hiding; native fire1/spot1 lights excluded; gameplay pending'}
  (out/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else None)
