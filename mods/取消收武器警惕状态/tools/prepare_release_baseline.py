"""Freeze the accepted v5 core into portable production sources (project only)."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]

def main():
    target = ROOT / 'src/release'
    if target.exists():
        raise RuntimeError('Release sources already exist; edit/review explicitly instead of overwriting')
    target.mkdir(parents=True)
    trial = ROOT / 'src/trial-v5'
    source = (trial / 'alert_trial.cpp').read_text(encoding='utf-8')
    core = source[:source.index('void emit(')]
    core = core.replace('#include "trial_evidence.hpp"', '#include "motion_evidence.hpp"\n#include "third_party_notices.hpp"')
    core = core.replace('HANDLE logfile=INVALID_HANDLE_VALUE;\n', '')
    worker = r'''
// Portable release lifecycle; the accepted v5 callback above is unchanged.
std::atomic<unsigned> release_status{};
void enable_permanent(){
    expiry.store(UINT64_MAX,std::memory_order_release);
    mode.store(2,std::memory_order_release);
}
DWORD WINAPI worker(void*){
    release_status.store(1);
    wchar_t exe[32768]{};
    if(!GetModuleFileNameW(nullptr,exe,32768)){release_status.store(2);return 1;}
    base=A(GetModuleHandleW(nullptr));
    std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    Memory m;unsigned char code[32]{};
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
       ||!m.read(base+0x2372de9,code,32)||std::memcmp(code,alert::entry_code,6)){
        release_status.store(2);return 2;
    }
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x2372de9),&alert_bridge_entry,safetyhook::InlineHook::StartDisabled);
    if(!made||made->original_bytes().size()>13){release_status.store(4);return 3;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){
        release_status.store(4);return 4;
    }
    hook=new safetyhook::InlineHook(std::move(*made));alert_original_entry=hook->original<void*>();
    if(!hook->enable()){release_status.store(4);return 5;}
    enable_permanent();release_status.store(3);
    return 0;
}
}
// 0 = not started; 1 = checking; 2 = unsupported host/code; 3 = active; 4 = initialization failed.
extern "C" __declspec(dllexport) unsigned SheathedAlertStatus(){return release_status.load();}
extern "C" void alert_before_step(alert::BridgeFrame* f) noexcept {before(f);}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){
        DisableThreadLibraryCalls(module);
        auto t=CreateThread(nullptr,0,worker,module,0,nullptr);
        if(t)CloseHandle(t);else release_status.store(4);
    }
    return TRUE;
}
'''
    (target / 'sheathed_alert.cpp').write_text(core + worker, encoding='utf-8')
    for name in ('native_bridge.S', 'native_bridge.hpp'):
        shutil.copyfile(trial / name, target / name)
    shutil.copyfile(trial / 'trial_evidence.hpp', target / 'motion_evidence.hpp')
    prior = ROOT.parent / '冥想功能'
    shutil.copyfile(prior / 'src/observer_host.hpp', target / 'observer_host.hpp')
    firearm = ROOT.parent / '火枪免装弹'
    notices = (firearm / 'src/third_party_notices.hpp').read_text(encoding='utf-8')
    (target / 'third_party_notices.hpp').write_text(notices.replace('FirearmReloadLicenses', 'SheathedAlertLicenses'), encoding='utf-8')
    (ROOT / 'docs').mkdir(exist_ok=True)
    shutil.copyfile(firearm / 'docs/THIRD_PARTY_NOTICES.txt', ROOT / 'docs/THIRD_PARTY_NOTICES.txt')
    dep = ROOT / 'vendor/safetyhook-0.6.9'
    dep.mkdir(parents=True)
    for name in ('LICENSE', 'SOURCE.json', 'safetyhook.cpp', 'safetyhook.hpp', 'Zydis.c', 'Zydis.h'):
        shutil.copyfile(prior / 'research/third_party/safetyhook-0.6.9' / name, dep / name)
    tests = (ROOT / 'tests/motion_term_policy_tests.cpp').read_text(encoding='utf-8')
    tests = tests.replace('#include "alert_trial.cpp"', '#include "sheathed_alert.cpp"')
    tests = tests.replace('    CHECK(blocked.load()==11&&unavailable.load()==11);', '''    CHECK(blocked.load()==11&&unavailable.load()==11);
    mode.store(0);expiry.store(0);enable_permanent();
    CHECK(mode.load()==2&&expiry.load()==UINT64_MAX);
    CHECK(expiry.load()>GetTickCount64()+300000);
    f.rax=0x123456789abcde00;before(&f);
    CHECK(f.rax==0x123456789abcde01&&blocked.load()==12);
    CHECK(mode.load()==2&&expiry.load()==UINT64_MAX);''')
    tests = tests.replace('All 11 scoped movement expressions:', 'Production permanent mode and all 11 scoped movement expressions:')
    (ROOT / 'tests/release_policy_tests.cpp').write_text(tests, encoding='utf-8')
    print('Production sources frozen from accepted v5; original trial untouched.')

if __name__ == '__main__':
    main()
