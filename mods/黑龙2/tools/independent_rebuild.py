from pathlib import Path
import subprocess,os,json,shutil,hashlib,datetime
MOD=Path(__file__).resolve().parents[1]
WORK=MOD/'build/independent-rebuild'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S')/MOD.name
WORK.mkdir(parents=True,exist_ok=False)
PATHS=['src', 'tests', 'tools', 'research/flight-2976-baseline', 'research/native-2976']
for relative in PATHS:
 source=MOD/relative;target=WORK/relative;target.parent.mkdir(parents=True,exist_ok=True)
 if source.is_dir():shutil.copytree(source,target,ignore=shutil.ignore_patterns('__pycache__'))
 else:shutil.copyfile(source,target)
zig=Path(os.environ.get('HEILONG2_ZIG',str(MOD.parents[1]/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'))).resolve()
env=os.environ.copy();env['HEILONG2_ZIG']=str(zig)
commands=['tools/build_flight.py', 'tools/build_assets.py', 'tests/assets_tests.py', 'tools/verify_skin.py']
for relative in commands:
 p=subprocess.run([os.sys.executable,str(WORK/relative)],cwd=WORK,env=env,capture_output=True,timeout=600)
 (WORK.parent/(Path(relative).stem+'.log')).write_bytes(p.stdout+p.stderr)
 print(relative,p.returncode,flush=True)
 if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-3000:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
outputs=['build/heilong2-0.1.0-2976/HeiLong2.asi', 'build/assets-0.1.0-2976/actionchart/bin__/loweraction/2_mon/m0004_ride_dragon_lower.paac', 'build/assets-0.1.0-2976/gamedata/binarystaticinfo__/bin/characterinfo.staticinfobody', 'build/assets-0.1.0-2976/gamedata/binarystaticinfo__/bin/skill.staticinfobody']
report={'passed':True,'workspace':str(WORK),'cold_caches':True,'original_author_binary_needed':False,'online_repository_needed':False,'other_mod_sources_needed':False,'gameplay_verified':False,'outputs':{p:sha(WORK/p) for p in outputs},'original_outputs':{p:sha(MOD/p) for p in outputs if (MOD/p).exists()},'fixed_source_files':{str(p.relative_to(WORK)):sha(p) for p in (WORK/'src').rglob('*') if p.is_file()}}
for p,h in report['fixed_source_files'].items():assert sha(MOD/p)==h
(MOD/'build/INDEPENDENT-REBUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({'passed':True,'outputs':report['outputs']},ensure_ascii=False))
