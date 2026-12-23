from pathlib import Path
import sys,json,hashlib,subprocess
sys.dont_write_bytecode=True
M=Path('E:/RED MOD/mods/黑龙2');sys.path.insert(0,str(M/'tools'));import build_load_trace as b
exe=b.OUT/'LoadTraceTests.exe';b.run([b.ZIG,'c++','-std=c++17','-O2','-DNOMINMAX','-I',b.SRC,M/'tests/load_trace_tests.cpp',b.SRC/'game/crash_trace.cpp','-municode','-o',exe],'compile-load-trace-tests')
path=b.OUT/'trace-selftest.log';assert not path.exists()
text=b.run([exe,path],'load-trace-tests');print(text)
old=M/'src/expanded-flight-0.3.0';diff=[]
for p in old.rglob('*'):
 if not p.is_file():continue
 q=b.SRC/p.relative_to(old)
 if p.read_bytes()!=q.read_bytes():diff.append(p.relative_to(old).as_posix())
assert sorted(diff)==['core/mod.cpp','version.h']
# Canonical text must reproduce the entire original core after removing observer bootstrap.
new=(b.SRC/'core/mod.cpp').read_text('utf-8-sig');original=(old/'core/mod.cpp').read_text('utf-8-sig');new=new.replace('#include "game/crash_trace.h"\n','');start=new.index('    wchar_t traceName[96]{};');end=new.index('    WriteDefaultIni();const Settings s=ReadSettings();',start);assert new[:start]+new[end:]==original
report={'observer_checks':text.count('PASS '),'does_not_suppress_exception':True,'bounded_records':8,'changed_existing_files':diff,'all_game_feature_sources_unchanged_after_removing_observer_bootstrap':True,'flight_fixture_checks':sum(x['checks'] for x in json.loads((b.OUT/'FIXTURE-RESULTS.json').read_text('utf8'))['scenarios']),'asi_sha256':hashlib.sha256((b.OUT/'HeiLong2.asi').read_bytes()).hexdigest(),'is_fix':False,'gameplay_verified':False}
(b.OUT/'TRACE-VERIFICATION.json').write_text(json.dumps(report,indent=2),'utf8');print(json.dumps(report))
