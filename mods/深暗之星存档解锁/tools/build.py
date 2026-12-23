from pathlib import Path
import subprocess,os,json,hashlib,re
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/0.1.3-2976';OUT.mkdir(parents=True,exist_ok=True)
ZIG=Path(os.environ.get('JIESUO_ZIG',str(ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe')))
UP=MOD/'src/upstream';LZ4=MOD/'src/dependencies/lz4'
def run(args,label):
 env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR=str(OUT/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local'),TEMP=str(OUT),TMP=str(OUT))
 p=subprocess.run(list(map(str,args)),cwd=OUT,env=env,capture_output=True,timeout=240);(OUT/(label+'.log')).write_bytes(p.stdout+p.stderr);print(label,p.returncode,flush=True)
 if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-4000:])
 return p.stdout
flags=[ZIG,'c++','-std=c++20','-O2','-DNOMINMAX','-I',UP,'-I',LZ4]
if __name__=='__main__':
 objects=[]
 for name in ['lz4','lz4hc']:
  obj=OUT/(name+'.obj');run([ZIG,'cc','-O2','-I',LZ4,'-c',LZ4/(name+'.c'),'-o',obj],'compile-'+name);objects.append(obj)
 from native_marker_evidence import extract
 extract(OUT/'native-default-marker-2976.bin')
 native=OUT/'NativeMarkerTests.exe';run(flags+[MOD/'tests/native-default-marker-tests.cpp','-municode','-o',native],'compile-native-markers');run([native,OUT/'native-default-marker-2976.bin'],'native-markers')
 from native_main_evidence import extract as extract_main
 extract_main(OUT/'native-main-2976.bin')
 main_test=OUT/'NativeMainTests.exe';run(flags+[MOD/'tests/native-main-tests.cpp','-municode','-o',main_test],'compile-native-main');run([main_test,OUT/'native-main-2976.bin'],'native-main')
 sources=[MOD/'src/unlock_core.cpp',*[UP/p for p in ['parc_engine.cpp','save_parser_cpp.cpp','parc_serializer.cpp','save_writer.cpp']],*objects]
 common=flags+['-I',MOD/'src']
 test=OUT/'CoreTests.exe';run(common+[MOD/'tests/core_tests.cpp',*sources,'-municode','-lbcrypt','-o',test],'compile-core-tests')
 log=run([test,MOD/'research/samples/baseline-2976.save',OUT/'test-copies'],'core-tests')
 print(log.decode('utf8','replace'))

 gui=OUT/'ShenAnZhiXingJieSuo.exe';run(common+[MOD/'src/gui.cpp',*sources,'-municode','-mwindows','-lbcrypt','-lcomdlg32','-lgdi32','-o',gui],'compile-gui')
 run([gui,'--self-test',MOD/'research/samples/baseline-2976.save'],'gui-self-test')
 failed=MOD/'research/failure-0.1.2/save.save'
 if failed.exists():run([gui,'--self-test-repair',failed],'gui-knowledge-repair-test')
 report={'game_build':2976,'core_checks':int(re.search(rb'CHECKS (\d+)',log)[1]),'hidden_gui_state_test':True,'hidden_gui_knowledge_repair_test':True if failed.exists() else None,'actual_native_marker_test':True,'actual_native_main_flag_test':True,'game_reload_verified':False,'exe_sha256':hashlib.sha256(gui.read_bytes()).hexdigest(),'toolchain_sha256':hashlib.sha256(ZIG.read_bytes()).hexdigest(),'source_hashes':{str(p.relative_to(MOD)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (MOD/'src').rglob('*') if p.is_file()}}
 (OUT/'BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 print('GUI and native tests passed')
