"""Build seven isolated maintenance updates; no deployment or release promotion."""
from pathlib import Path
import os,sys,json,hashlib,shutil,subprocess
from prepare_dependency import prepare
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
MED=ROOT/'mods/冥想功能';ZIG=MED/'.venv/Lib/site-packages/ziglang/zig.exe'
COMMON=HERE/'build';COMMON.mkdir(exist_ok=True)
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(COMMON/'zig-global');env['ZIG_LOCAL_CACHE_DIR']=str(COMMON/'zig-local')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,out,label,timeout=240):
 print(label,flush=True)
 p=subprocess.run(list(map(str,args)),cwd=ROOT,env=env,capture_output=True,timeout=timeout)
 (out/(label+'.log')).write_bytes(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(label+'\n'+(p.stdout+p.stderr).decode('utf8','replace')[-2500:])
 return (p.stdout+p.stderr).decode('utf8','replace')
def flags(dep,src=None):
 return [ZIG,'c++','-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',dep]+(['-I',src] if src else [])
SPECS=[
 ('滑翔弓模型闪现修复','GongMoXingXiuFu','1.0.1','src',['runtime.cpp'],'BackBowVisibilityStatus',2,2),
 ('火枪免装弹','HuoQiangMianZhuangDan','1.0.2','src/game-2850',['firearm_release.cpp','native_bridge.S'],'FirearmReloadStatus',2,2),
 ('冥想功能','MingXiang','1.4.1','src/speed-effects-2850',['release_runtime.cpp','sequence_npc_scale_thunk.S'],'CrimsonMeditationInitializationResult',5,5),
 ('取消收武器警惕状态','QuXiaoJingJieZhuangTai','1.0.2','src/game-2850',['sheathed_alert.cpp','native_bridge.S'],'SheathedAlertStatus',2,2),
 ('提灯按需显示','TiDengYinCang','1.0.1','src',['runtime.cpp'],'LanternVisibilityStatus',2,2),
 ('体术与勇气动作','ShengJiDongHua','1.0.3','src',['action_runtime.cpp'],'CrimsonMartialValorInitializationResult',5,5),
 ('无限生存与风雨项链零冷却','ShengCunHeLengQue','1.0.5','src/game-2850',['dmm_bootstrap.cpp','dmm_resources.cpp','dmm_protection.cpp'],'CrimsonSurvivalInitializationResult',3,10)]
def main():
 raise RuntimeError('Historical seven-Mod build retired after F12 merge. Use mods/冥想功能/tools/build_actions_merge.py for the merged source; other sealed builds are maintenance evidence.')
 dep=COMMON/'standard';surv=COMMON/'survival'
 prepare(MED/'research/third_party/safetyhook-0.6.9',dep)
 prepare(ROOT/'mods/无限生存与风雨项链零冷却/vendor/safetyhook-0.6.9',surv)
 assert sha(dep/'Zydis.c')==sha(surv/'Zydis.c')
 run([ZIG,'cc','-O2','-DZYDIS_STATIC_BUILD','-I',dep,'-c',dep/'Zydis.c','-o',COMMON/'zydis.obj'],COMMON,'compile-zydis')
 for d in [dep,surv]:
  run([x for x in flags(d) if x!='-Werror']+['-c',d/'safetyhook.cpp','-o',d/'hook.obj'],COMMON,'compile-hook-'+d.name)
  run(flags(d)+['-shared',HERE/'test_module.cpp',d/'hook.obj',COMMON/'zydis.obj','-o',COMMON/(d.name+'.dll')],COMMON,'compile-test-'+d.name)
 run(flags(dep)+['-municode',HERE/'test_host.cpp','-o',COMMON/'test_host.exe'],COMMON,'compile-test-host')
 for mode in ['normal','failure']:
  result=run([COMMON/'test_host.exe',COMMON/'standard.dll',COMMON/'survival.dll']+(['failure'] if mode=='failure' else []),COMMON,'test-'+mode,60)
  print(result,flush=True)
 run([ZIG,'c++','-std=c++23','-O2','-municode',HERE/'load_host.cpp','-o',COMMON/'load_host.exe'],COMMON,'compile-load-host')
 reports=[]
 for folder,name,version,source,entries,symbol,wrong_name,wrong_hash in SPECS:
  mod=ROOT/'mods'/folder;out=mod/'build'/('patch-coordination-'+version);out.mkdir(parents=True,exist_ok=True)
  if (out/'SEALED.json').exists():raise RuntimeError('Sealed output '+str(out))
  src=mod/'src'/('patch-coordination-'+version)
  # Never recursively copy an output nested in the source directory.
  src.mkdir(parents=True,exist_ok=True)
  original=mod/source
  for p in original.iterdir():
   if p.name.startswith('patch-coordination-'):continue
   dest=src/p.name
   if p.is_file():shutil.copyfile(p,dest)
   elif p.name=='vendor':shutil.copytree(p,dest,dirs_exist_ok=True)
  selected=surv if name=='ShengCunHeLengQue' else dep
  copied=out/'dependency';copied.mkdir(exist_ok=True)
  for p in selected.iterdir():
   if p.is_file():shutil.copyfile(p,copied/p.name)
  shutil.copyfile(COMMON/'zydis.obj',out/'zydis.obj')
  extra=[]
  if name=='MingXiang':
   shutil.copyfile(MED/'build/speed-effects-2850/entity_guards.hpp',out/'entity_guards.hpp')
   # The IAT transaction also participates; no gameplay callbacks hold the lock.
   speed=src/'sequence_speed.inl';text=speed.read_text('utf8')
   needle='bool speed_install(){';assert text.count(needle)==1
   text='#include "process_patch_guard.hpp"\n'+text.replace(needle,needle+'\n    redmod::ProcessPatchGuard patch_guard; if(!patch_guard)return false;')
   speed.write_text(text,encoding='utf8')
   extra=['-DMEDITATION_NPC_FACTOR=15','-I',out]
  if name=='ShengCunHeLengQue':extra=['-DSURVIVAL_DMM']
  asi=out/(name+'.asi');objects=[copied/'hook.obj',out/'zydis.obj']
  run(flags(copied,src)+extra+['-shared',*[src/x for x in entries],*objects,'-lbcrypt','-luser32','-o',asi],out,'compile-asi')
  pe_checks=[]
  for host,expected in [('load_host.exe',wrong_name),('CrimsonDesert.exe',wrong_hash)]:
   shutil.copyfile(COMMON/'load_host.exe',out/host)
   run([out/host,asi,symbol,expected],out,'reject-'+host,30);pe_checks.append(host)
  record={'mod':folder,'asi_name':name+'.asi','version':version,'asi_sha256':sha(asi),
   'source':str(src.relative_to(mod)),'source_files':{str(p.relative_to(src)):sha(p) for p in src.rglob('*') if p.is_file()},
   'dependency':json.loads((copied/'PATCH.json').read_text()),'wrong_host_checks':pe_checks,
   'shared_mutex_fixture_passed':True,'gameplay_verified':False,'deployed':False}
  (out/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8');reports.append(record)
 (COMMON/'BUILDS.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf8')
 print('ALL SEVEN BUILT; NO PACKAGES PROMOTED',flush=True)
if __name__=='__main__':main()
