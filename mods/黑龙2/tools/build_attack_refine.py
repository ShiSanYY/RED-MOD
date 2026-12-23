"""Offline HeiLong2 build, with a fixed local dependency and isolated output/cache paths."""
from pathlib import Path
import os,sys,subprocess,hashlib,json
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];SRC=MOD/'src/attack-refine-0.3.3';OUT=MOD/'build/attack-refine-0.3.3-2976';OUT.mkdir(parents=True,exist_ok=True)
ZIG=Path(os.environ.get('HEILONG2_ZIG',str(ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe')));DEP=MOD/'src/dependencies/hde64'
SOURCES=[SRC/p for p in ['core/mod.cpp','core/log.cpp','core/paths.cpp','game/mem.cpp','game/farhook.cpp','game/tables.cpp','game/conditions.cpp','game/sites.cpp','game/takeoff.cpp','game/damage.cpp','game/crash_trace.cpp']]
def sha(b):return hashlib.sha256(b).hexdigest()
def run(args,label,timeout=240):
    env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR=str(OUT/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local'),LOCALAPPDATA=str(OUT/'runtime-data'))
    (OUT/'runtime-data').mkdir(exist_ok=True)
    p=subprocess.run(list(map(str,args)),cwd=OUT,env=env,capture_output=True,timeout=timeout)
    (OUT/(label+'.log')).write_bytes(p.stdout+p.stderr)
    print(label,p.returncode,flush=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-6000:])
    return p.stdout.decode('utf8','replace')
def main():
    ini=(SRC/'HeiLong2.ini').read_bytes();generated=OUT/'generated';generated.mkdir(exist_ok=True)
    (generated/'ini_default.h').write_text('#pragma once\n#include <cstddef>\ninline constexpr unsigned char kDefaultIni[]={'+','.join(str(x) for x in ini)+'};\ninline constexpr std::size_t kDefaultIniSize=sizeof(kDefaultIni);\n','utf8')
    hde=OUT/'hde64.obj';run([ZIG,'cc','-O2','-I',DEP,'-c',DEP/'hde64.c','-o',hde],'compile-hde')
    flags=[ZIG,'c++','-std=c++17','-fms-extensions','-O2','-DWIN32_LEAN_AND_MEAN','-DNOMINMAX','-I',SRC,'-I',DEP,'-I',generated]
    asi=OUT/'HeiLong2.asi';run(flags+['-shared',SRC/'dllmain.cpp',*SOURCES,hde,'-lbcrypt','-o',asi],'compile-asi')
    # Upstream engine tests have compiler-dependent prologues, and must stay unoptimized.
    test=OUT/'SitesTest.exe';run([x for x in flags if x!='-O2']+['-O0',MOD/'tests/flight-baseline/upstream/sites_test.cpp',*SOURCES[1:],hde,'-o',test],'compile-upstream-test')
    run([test],'run-upstream-test')
    evidence=json.loads((MOD/'research/flight-2976-baseline/NATIVE-AUDIT.json').read_text('utf8'))
    h='#pragma once\nstruct NativeGuard {unsigned rva,len;unsigned char bytes[64];};\ninline constexpr NativeGuard native_guards[]={\n'
    guards=[(r['rva'],bytes.fromhex(r['original'])) for r in evidence['sites']]
    guards.append((int(evidence['caller_rva'],16),bytes.fromhex(''.join(i['bytes'] for i in evidence['caller_instructions'][:7]))))
    guards.append((int(evidence['ceiling_native_field']['field_read_rva'],16),bytes.fromhex(''.join(i['bytes'] for i in evidence['ceiling_native_field']['instructions']))))
    for r,b in guards:h+='{'+str(r)+','+str(len(b))+',{'+','.join(str(x) for x in b)+'}},\n'
    h+='};\nstruct NativeTable {unsigned resolver,global,name,len;const char*text;unsigned char bytes[512];};\ninline constexpr NativeTable native_tables[]={\n'
    for r in evidence['table_native_contracts']:
        b=bytes.fromhex(r['bytes']);h+='{'+','.join(str(int(r[k],16)) for k in ('resolver_rva','global_rva','name_rva'))+','+str(len(b))+',"'+r['name']+'",{'+','.join(str(x) for x in b)+'}},\n'
    h+='};\ninline constexpr unsigned native_ceiling_offset='+str(evidence['ceiling_native_field']['offset'])+';\n'
    h+='inline constexpr unsigned native_action='+str(int(evidence['action_start_rva'],16))+';\n'
    b=(MOD/'research/flight-2976-baseline/start-action-native.bin').read_bytes();h+='inline constexpr unsigned char native_action_bytes[]={'+','.join(str(x) for x in b)+'};\n'
    h+='\ninline constexpr unsigned char damage_native_entry[]={'+','.join(str(x) for x in (MOD/'research/expanded-0.3.0/native/code/17ae080.bin').read_bytes()[:35])+'};\n'
    (generated/'fixture_native.h').write_text(h,'utf8')
    fixture=OUT/'FlightFixture.exe';run(flags+['-DHEILONG_TESTING',MOD/'tests/expanded_flight_fixture.cpp',*SOURCES,hde,'-lbcrypt','-o',fixture],'compile-flight-fixture')
    scenarios=['default','custom','disabled','bad_byte','bad_caller','bad_loader','already_patched','wrong_row','extra_ceiling','stale_record','missing_table','bad_config','protected_settings','bad_damage_byte']
    results=[]
    for scenario in scenarios:
        output=run([fixture,scenario],'fixture-'+scenario);results.append({'scenario':scenario,'passed':True,'checks':output.count('PASS '),'log_sha256':sha((OUT/('fixture-'+scenario+'.log')).read_bytes())})
    (OUT/'FIXTURE-RESULTS.json').write_text(json.dumps({'normal_startup':True,'scenarios':results,'native_evidence_sha256':sha((MOD/'research/flight-2976-baseline/NATIVE-AUDIT.json').read_bytes()),
        'scope':'Production feature path in isolated executable; independently saved native entry/caller/loader/resolvers, simulated table records and instrumented native continuation; not gameplay'},indent=2),'utf8')
    host=OUT/'load_host.exe';run(flags+[MOD/'tests/flight-baseline/load_host.cpp','-municode','-o',host],'compile-load-host')
    run([host,asi,'2'],'reject-wrong-name')
    import shutil
    named=OUT/'CrimsonDesert.exe';shutil.copyfile(host,named);run([named,asi,'2'],'reject-wrong-hash')
    report={'asi_sha256':sha(asi.read_bytes()),'upstream_tag':'v1.1.7','game_build':2976,'development_only':True, 'delivery_ready':False,
        'sources':{str(p.relative_to(MOD)):sha(p.read_bytes()) for p in SRC.rglob('*') if p.is_file()},
        'dependencies':{str(p.relative_to(MOD)):sha(p.read_bytes()) for p in DEP.rglob('*') if p.is_file()},
        'toolchain':str(ZIG),'toolchain_sha256':sha(ZIG.read_bytes()),'gameplay_verified':False,'production_has_test_macro':False}
    (OUT/'BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    print(json.dumps({'asi_sha256':report['asi_sha256'],'upstream_test':'passed'},ensure_ascii=False))
if __name__=='__main__':main()
