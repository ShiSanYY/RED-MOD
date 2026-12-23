"""Positive and negative production host-hash gates without loading a Mod."""
from audit_2949 import *
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import flags,run,COMMON

def main():
    groups={}
    for mod in SPECS:
        files=list((ROOT/'mods'/mod/'src/game-2949').rglob('observer_host.hpp'))
        if mod=='技能升级解限和派遣任务要求解除':continue
        assert files,mod
        for p in files:groups.setdefault(sha(p.read_bytes()),[]).append((mod,p))
    out=ROOT/'tools/maintenance/build-2949';out.mkdir(exist_ok=True);reports=[]
    for index,(digest,items) in enumerate(groups.items()):
        header=items[0][1];source=out/f'host-{index}.cpp';exe=out/f'host-{index}.exe'
        source.write_text('#include "'+header.as_posix()+'"\n#include <cstdio>\nint wmain(int argc,wchar_t** argv){if(argc!=3)return 1;bool good=meditation::observer_host::supported_file(argv[1]);bool old=meditation::observer_host::supported_file(argv[2]);std::printf("current=%d old=%d\\n",good,old);return good&&!old?0:2;}\n',encoding='utf8')
        run(flags(COMMON/'standard')+['-municode',source,'-lbcrypt','-o',exe],out,f'compile-host-{index}')
        result=run([exe,NEW,OLD],out,f'run-host-{index}')
        reports.append({'header_sha256':digest,'mods':[m for m,p in items],'result':result.strip(),'scope':'production file hash accepts current EXE and rejects old EXE; not complete game initialization'})
    mod='技能升级解限和派遣任务要求解除';src=ROOT/'mods'/mod/'src/game-2949'
    source=out/'skill-host.cpp';exe=out/'skill-host.exe'
    source.write_text('#define WIN32_LEAN_AND_MEAN\n#include <windows.h>\n#include <cwchar>\nconst wchar_t* selected_path{};\nDWORD TestModuleFileNameW(HMODULE,wchar_t* out,DWORD size){auto n=std::wcslen(selected_path);if(n>=size)return 0;std::wcscpy(out,selected_path);return DWORD(n);}\n#define GetModuleFileNameW TestModuleFileNameW\n#include "'+(src/'runtime.cpp').as_posix()+'"\n#undef GetModuleFileNameW\nint wmain(int argc,wchar_t** argv){if(argc!=3)return 1;selected_path=argv[1];bool good=host_ok();selected_path=argv[2];bool old=host_ok();std::printf("current=%d old=%d\\n",good,old);return good&&!old?0:2;}\n',encoding='utf8')
    dep=ROOT/'mods'/mod/'build/dependency'
    run(flags(dep,src)+['-municode',source,dep/'hook.obj',dep/'zydis.obj','-lbcrypt','-luser32','-o',exe],out,'compile-skill-host')
    result=run([exe,NEW,OLD],out,'run-skill-host')
    reports.append({'mods':[mod],'source_sha256':sha((src/'runtime.cpp').read_bytes()),'result':result.strip(),'scope':'production host_ok with filename API redirected to supplied input; no initialization invoked'})
    save(OUT/'HOST-GATES.json',reports);print('PASS',len(groups),'distinct header gates and skill host gate across',len(SPECS),'ASIs')

if __name__=='__main__':main()
