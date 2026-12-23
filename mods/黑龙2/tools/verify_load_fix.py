from pathlib import Path
import sys,json,hashlib,subprocess
sys.dont_write_bytecode=True
M=Path('E:/RED MOD/mods/黑龙2');sys.path.insert(0,str(M/'tools'));import build_load_fix as b
abi=json.loads((M/'research/load-crash-0.3.0/NATIVE-ABI-11.json').read_text('utf8'));flags=sorted(abi['stack_byte_arguments'],key=lambda x:x['argument']);assert [x['argument'] for x in flags]==[6,7,8,9,10] and abi['result_pointer_argument']==11
G=b.OUT/'generated';(G/'native_abi11.h').write_text('#pragma once\ninline constexpr unsigned char native_flag_stack_offsets[]={'+','.join(str(x['entry_stack_offset']) for x in flags)+'};\ninline constexpr unsigned char native_output_stack_offset='+str(abi['result_pointer_entry_stack_offset'])+';\n','utf8')
p=M/'tests/damage_abi11_fixture.cpp';fixture=p.read_text('utf8');assert '0x75,0x09' in fixture and 'actual crash status 0x24' in fixture
common=[b.ZIG,'c++','-std=c++17','-fms-extensions','-O2','-DWIN32_LEAN_AND_MEAN','-DNOMINMAX','-DHEILONG_TESTING','-I',b.SRC,'-I',b.DEP,'-I',G]
fixed=b.OUT/'DamageAbi11Tests.exe';b.run(common+[p,*b.SOURCES,b.OUT/'hde64.obj','-lbcrypt','-o',fixed],'compile-abi11-tests');log=b.run([fixed],'damage-abi11-tests');print(log)
# Old production code must fail this independently native-driven wire test.
old=M/'src/expanded-flight-0.3.0';old_sources=[old/f.relative_to(b.SRC) for f in b.SOURCES if f.name!='crash_trace.cpp'];oldflags=[old if x==b.SRC else x for x in common];negative=b.OUT/'OldAbi10Negative.exe';b.run(oldflags+[p,*old_sources,b.OUT/'hde64.obj','-lbcrypt','-o',negative],'compile-old-abi10-negative')
env=__import__('os').environ.copy();env['LOCALAPPDATA']=str(b.OUT/'runtime-data');n=subprocess.run([str(negative)],cwd=b.OUT,env=env,capture_output=True,timeout=30);(b.OUT/'old-abi10-negative.log').write_bytes(n.stdout+n.stderr);assert n.returncode==1 and b'FAIL all eleven arguments' in n.stdout and b'FAIL actual crash status' in n.stdout,'old ABI must fail independently';print('Old 10-argument production FAILED native wire regression as expected.')
policy=b.OUT/'DamagePolicyTests.exe';b.run(common+[M/'tests/damage_policy_tests.cpp','-o',policy],'compile-damage-policy-tests');plog=b.run([policy],'damage-policy-tests');assert 'CHECKS 227' in plog
trace=b.OUT/'LoadTraceTests.exe';b.run(common+[M/'tests/load_trace_tests.cpp',b.SRC/'game/crash_trace.cpp','-municode','-o',trace],'compile-trace-tests');tlog=b.run([trace,b.OUT/('trace-selftest-'+str(__import__('time').time_ns())+'.log')],'trace-tests');assert tlog.count('PASS ')==4
assert 'RESULT failures=0' in log
report={'passed':True,'native_abi_independent':abi,'abi11_checks':log.count('PASS '),'old_original_code_rejected_by_same_native_fixture':True,'old_exit_code':n.returncode,'damage_policy_checks':227,'trace_checks':4,'flight_fixture_checks':sum(x['checks'] for x in json.loads((b.OUT/'FIXTURE-RESULTS.json').read_text('utf8'))['scenarios']),'actual_crash_shape_regression':True,'asi_sha256':hashlib.sha256((b.OUT/'HeiLong2.asi').read_bytes()).hexdigest(),'game_fix_verified':False,'game_source_written':False,'real_save_written':False}
(b.OUT/'FIX-VERIFICATION.json').write_text(json.dumps(report,indent=2),'utf8');print(json.dumps({k:v for k,v in report.items() if k!='native_abi_independent'}))
