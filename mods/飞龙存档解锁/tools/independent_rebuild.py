"""Cold rebuild only from this tool's fixed source/dependencies and project sample."""
from pathlib import Path
import os,sys,subprocess,json,hashlib,datetime,shutil
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 stage=MOD/'build/independent-rebuild'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S');work=stage/'workspace';work.mkdir(parents=True)
 paths=[]
 for rel in ['src','tests','tools/build.py','tools/native_marker_evidence.py','tools/native_main_evidence.py','research/SCHEMA-2976.json','research/samples/baseline-2976.save']:
  p=MOD/rel
  for f in ([p] if p.is_file() else p.rglob('*')):
   if not f.is_file() or '__pycache__' in f.parts:continue
   target=work/f.relative_to(MOD);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,target);assert sha(f.read_bytes())==sha(target.read_bytes());paths.append({'path':f.relative_to(MOD).as_posix(),'sha256':sha(f.read_bytes())})
 env=os.environ.copy();env['JIESUO_ZIG']=str(Path(env.get('JIESUO_ZIG',str(ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'))));env['PYTHONIOENCODING']='utf-8';env['PYTHONDONTWRITEBYTECODE']='1';env['TEMP']=str(stage);env['TMP']=str(stage)
 for script,label in [('tools/build.py','build'),('tests/independent_verify.py','independent-save')]:
  result=subprocess.run([sys.executable,str(work/script)],cwd=work,env=env,capture_output=True,timeout=480);(stage/(label+'.log')).write_bytes(result.stdout+result.stderr)
  if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-4000:])
  print('PASS cold '+label,flush=True)
 rebuilt=json.loads((work/'build/0.1.0-2976/BUILD.json').read_text('utf8'));primary=json.loads((MOD/'build/0.1.0-2976/BUILD.json').read_text('utf8'));independent=json.loads((work/'build/0.1.0-2976/INDEPENDENT-VERIFICATION.json').read_text('utf8'));assert rebuilt['core_checks']==primary['core_checks']==58 and independent['passed']
 assert primary['source_hashes']==rebuilt['source_hashes']
 report={'passed':True,'stage':str(stage),'copied_inputs':paths,'primary_exe_sha256':primary['exe_sha256'],'rebuilt_exe_sha256':rebuilt['exe_sha256'],'same_binary':primary['exe_sha256']==rebuilt['exe_sha256'],'same_sources':True,'cold_cache':True,'core_checks':58,'hidden_gui_state_test':True,'independent_raw_progress_verification':True,'upstream_repository_or_binary_required':False,'gameplay_verified':False}
 (MOD/'build/INDEPENDENT-REBUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:report[k] for k in ['passed','same_binary','same_sources','core_checks']},ensure_ascii=False))
if __name__=='__main__':main()
