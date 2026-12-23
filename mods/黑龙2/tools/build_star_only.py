from pathlib import Path
import sys,json,hashlib,shutil
M=Path(__file__).resolve().parents[1];sys.path.insert(0,str(M/'tools'));import build_attack_refine as b
b.SRC=M/'src/star-only-0.3.5';b.OUT=M/'build/star-only-0.3.5-2976';b.SOURCES=[b.SRC/p.relative_to(M/'src/attack-refine-0.3.3') for p in b.SOURCES];G=b.OUT/'generated';G.mkdir(exist_ok=True)
ini=(b.SRC/'HeiLong2.ini').read_bytes();(G/'ini_default.h').write_text('#pragma once\n#include <cstddef>\ninline constexpr unsigned char kDefaultIni[]={'+','.join(str(x) for x in ini)+'};\ninline constexpr std::size_t kDefaultIniSize=sizeof(kDefaultIni);\n','utf8')
for n in ['fixture_native.h','native_abi11.h']:shutil.copyfile(M/'build/attack-refine-0.3.3-2976/generated'/n,G/n)
b.run([b.ZIG,'cc','-O2','-I',b.DEP,'-c',b.DEP/'hde64.c','-o',b.OUT/'hde64.obj'],'compile-hde')
flags=[b.ZIG,'c++','-std=c++17','-fms-extensions','-O2','-DWIN32_LEAN_AND_MEAN','-DNOMINMAX','-I',b.SRC,'-I',b.DEP,'-I',G];obj=b.OUT/'hde64.obj'
b.run(flags+['-shared',b.SRC/'dllmain.cpp',*b.SOURCES,obj,'-lbcrypt','-o',b.OUT/'HeiLong2.asi'],'compile-asi')
# Saved native table fixtures; user INI globals=1 must still leave all global code untouched.
s=(M/'tests/expanded_flight_fixture.cpp').read_text('utf8');start=s.index('    const bool initialized=');s=s[:start]+'''    const bool initialized=fp::Mod::FixtureInitialize();
    if(mode=="bad_loader"||mode=="bad_damage_byte") {
        check(!initialized && HeiLong2InitializationStatus()==5 && HeiLong2AppliedFeatures()==0,"native mismatch rejects before writes");
    } else if(mode=="wrong_row"||mode=="extra_ceiling"||mode=="stale_record") {
        check(!initialized && HeiLong2InitializationStatus()==4,"invalid table rejects ceiling");
        float v=0;memcpy(&v,vehicle[0].data.data()+native_ceiling_offset,4);check(v==1350,"invalid native identity writes no rows");
    } else if(mode=="missing_table")check(!initialized,"unavailable table safely pending");
    else {
        check(initialized,"production normal initialization");
        check(HeiLong2EnabledFeatures()==(mode=="disabled"?0u:1u) && HeiLong2AppliedFeatures()==(mode=="disabled"?0u:1u),"shared options forcibly disabled even in old user INI");
        for(unsigned i=0;i<34;++i) {
            float v=0;memcpy(&v,vehicle[i].data.data()+native_ceiling_offset,4);
            float expected=i==0?(mode=="disabled"?1350.0f:mode=="custom"?2100.0f:FLT_MAX):i==1?1350.0f:FLT_MAX;
            check(v==expected,"only Dragon ceiling changes; Wyvern stays native");
            float decoy=0;memcpy(&decoy,vehicle[i].data.data()+0x120,4);check(decoy==(i<2?1350.0f:0.0f),"other fields preserved");
        }
    }
    check(memcmp(image+native_action,native_action_bytes,15)==0,"shared takeoff entry untouched");
    for(unsigned i=0;i<3;++i)check(memcmp(image+native_guards[i].rva,native_guards[i].bytes,native_guards[i].len)==0,"global flight patch absent");
    fp::Mod::FixtureRemove();VirtualFree(image,0,MEM_RELEASE);
    printf("RESULT %s failed=%u\\n",mode.c_str(),failed);return failed?1:0;
}
''';(M/'tests/star_only_flight_fixture.cpp').write_text(s,'utf8')
common=flags+['-DHEILONG_TESTING'];checks={}
for name,p,srcs in [('abi11',M/'tests/star_only_abi11_fixture.cpp',b.SOURCES),('flight',M/'tests/star_only_flight_fixture.cpp',b.SOURCES),('policy',M/'tests/star_only_policy_tests.cpp',[])]:
 exe=b.OUT/(name+'.exe');b.run(common+[p,*srcs,obj,'-lbcrypt','-o',exe],'compile-'+name)
 if name=='flight':
  checks[name]={}
  for mode in ['default','custom','disabled','bad_config','protected_settings','bad_loader','bad_damage_byte','wrong_row','extra_ceiling','stale_record','missing_table']:out=b.run([exe,mode],'flight-'+mode);checks[name][mode]=out.count('PASS ')
 else:out=b.run([exe],name+'-tests');checks[name]=out.count('PASS ') if name=='abi11' else int(out.split('CHECKS ')[1].split()[0])
trace=b.OUT/'trace.exe';b.run(common+[M/'tests/load_trace_tests.cpp',b.SRC/'game/crash_trace.cpp','-municode','-o',trace],'compile-trace');out=b.run([trace,b.OUT/'trace-isolated.log'],'trace-tests');checks['trace']=out.count('PASS ')
host=b.OUT/'load_host.exe';b.run(flags+[M/'tests/flight-baseline/load_host.cpp','-municode','-o',host],'compile-host');b.run([host,b.OUT/'HeiLong2.asi','2'],'reject-wrong-name');shutil.copyfile(host,b.OUT/'CrimsonDesert.exe');b.run([b.OUT/'CrimsonDesert.exe',b.OUT/'HeiLong2.asi','2'],'reject-wrong-hash')
report={'passed':True,'version':'0.3.5','checks':checks,'asi_sha256':b.sha((b.OUT/'HeiLong2.asi').read_bytes()),'sources':{str(p.relative_to(M)):b.sha(p.read_bytes()) for p in b.SRC.rglob('*') if p.is_file()},'native_abi11_preserved':True,'game_verified':False}
(b.OUT/'BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps(report['checks']))
