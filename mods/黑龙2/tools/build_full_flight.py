from pathlib import Path
import sys,json,hashlib,shutil
M=Path(__file__).resolve().parents[1];sys.path.insert(0,str(M/'tools'));import build_attack_refine as b
b.SRC=M/'src/full-flight-0.3.6';b.OUT=M/'build/full-flight-0.3.6-2976';b.SOURCES=[b.SRC/p.relative_to(M/'src/attack-refine-0.3.3') for p in b.SOURCES];G=b.OUT/'generated';G.mkdir(exist_ok=True)
ini=(b.SRC/'HeiLong2.ini').read_bytes();(G/'ini_default.h').write_text('#pragma once\n#include <cstddef>\ninline constexpr unsigned char kDefaultIni[]={'+','.join(str(x) for x in ini)+'};\ninline constexpr std::size_t kDefaultIniSize=sizeof(kDefaultIni);\n','utf8')
for n in ['fixture_native.h','native_abi11.h']:shutil.copyfile(M/'build/attack-refine-0.3.3-2976/generated'/n,G/n)
b.run([b.ZIG,'cc','-O2','-I',b.DEP,'-c',b.DEP/'hde64.c','-o',b.OUT/'hde64.obj'],'compile-hde')
flags=[b.ZIG,'c++','-std=c++17','-fms-extensions','-O2','-DWIN32_LEAN_AND_MEAN','-DNOMINMAX','-I',b.SRC,'-I',b.DEP,'-I',G];obj=b.OUT/'hde64.obj'
b.run(flags+['-shared',b.SRC/'dllmain.cpp',*b.SOURCES,obj,'-lbcrypt','-o',b.OUT/'HeiLong2.asi'],'compile-asi')
common=flags+['-DHEILONG_TESTING'];checks={}
for name,p,srcs in [('abi11',M/'tests/star_only_abi11_fixture.cpp',b.SOURCES),('flight',M/'tests/full_flight_fixture.cpp',b.SOURCES),('policy',M/'tests/star_only_policy_tests.cpp',[])]:
 exe=b.OUT/(name+'.exe');b.run(common+[p,*srcs,obj,'-lbcrypt','-o',exe],'compile-'+name)
 if name=='flight':
  checks[name]={}
  for mode in ['default','custom','disabled','bad_config','protected_settings','bad_byte','bad_caller','already_patched','bad_loader','bad_damage_byte','wrong_row','extra_ceiling','stale_record','missing_table']:out=b.run([exe,mode],'flight-'+mode);checks[name][mode]=out.count('PASS ')
 else:out=b.run([exe],name+'-tests');checks[name]=out.count('PASS ') if name=='abi11' else int(out.split('CHECKS ')[1].split()[0])
trace=b.OUT/'trace.exe';b.run(common+[M/'tests/load_trace_tests.cpp',b.SRC/'game/crash_trace.cpp','-municode','-o',trace],'compile-trace');out=b.run([trace,b.OUT/'trace-isolated.log'],'trace-tests');checks['trace']=out.count('PASS ')
host=b.OUT/'load_host.exe';b.run(flags+[M/'tests/flight-baseline/load_host.cpp','-municode','-o',host],'compile-host');b.run([host,b.OUT/'HeiLong2.asi','2'],'reject-wrong-name');shutil.copyfile(host,b.OUT/'CrimsonDesert.exe');b.run([b.OUT/'CrimsonDesert.exe',b.OUT/'HeiLong2.asi','2'],'reject-wrong-hash')
report={'passed':True,'version':'0.3.6','checks':checks,'asi_sha256':b.sha((b.OUT/'HeiLong2.asi').read_bytes()),'sources':{str(p.relative_to(M)):b.sha(p.read_bytes()) for p in b.SRC.rglob('*') if p.is_file()},'native_abi11_preserved':True,'game_verified':False}
(b.OUT/'BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps(report['checks']))
