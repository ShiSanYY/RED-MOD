// Derived from Flight Freedom 1.1.7, MIT Copyright (c) 2026 Seth.
// HeiLong2 integration: fixed-build guards, external state paths, default features only.
#include "core/mod.h"
#include <atomic>
#include <cfloat>
#include <cmath>
#include <cwchar>
#include "core/host.h"
#include "core/log.h"
#include "core/paths.h"
#include "ini_default.h"
#include "game/build_contract.h"
#include "game/farhook.h"
#include "game/mem.h"
#include "game/process_patch_guard.hpp"
#include "game/signatures.h"
#include "game/sites.h"
#include "game/tables.h"
#include "game/takeoff.h"
#include "version.h"
#include "game/damage.h"
#include "game/crash_trace.h"

namespace {
std::atomic<unsigned> g_status{0}, g_enabled{0}, g_applied{0};
std::atomic<bool> g_stop{false};
HANDLE g_thread=nullptr, g_instance=nullptr;
bool g_reported=false;
struct Settings {float ceiling;bool zones,abyss,town,stays;};
float ReadSetting(const wchar_t* key, const wchar_t* fallback) {
    wchar_t buf[64]={};
    GetPrivateProfileStringW(L"settings",key,fallback,buf,_countof(buf),fp::Paths::File(FP_INI).c_str());
    wchar_t* end=nullptr; const double v=wcstod(buf,&end);
    while(end && (*end==L' ' || *end==L'\t')) ++end;
    if(end==buf || (end && *end) || !std::isfinite(v) || v>FLT_MAX || v<-FLT_MAX) {
        LOG_ERR("[settings] invalid %ls; using default %ls",key,fallback); return float(wcstod(fallback,nullptr));
    }
    return float(v);
}
bool Toggle(const wchar_t* key) {
    const float v=ReadSetting(key,L"1");
    if(v!=0 && v!=1) {LOG_ERR("[settings] %ls must be 0 or 1; using 1",key);return true;}
    return v==1;
}
Settings ReadSettings() {
    Settings s{ReadSetting(L"Ceiling",L"-1"),Toggle(L"NoFlyZones"),Toggle(L"AbyssSummon"),Toggle(L"TownFlight"),Toggle(L"BlackstarStays")};
    if(s.ceiling<0 && s.ceiling!=-1) {LOG_ERR("[settings] Ceiling must be -1, 0 or positive; using -1");s.ceiling=-1;}
    if(ReadSetting(L"PlatformSummon",L"0")!=0 || ReadSetting(L"Probe",L"0")!=0)
        LOG("[settings] PlatformSummon and Probe are not enabled in this release; ignored");
    LOG("[scope] Deepstar-only damage/speed/endurance; four shared flight features authorized");
    g_enabled.store((s.ceiling!=0?1u:0u)|(s.zones?2u:0u)|(s.abyss?4u:0u)|(s.town?8u:0u)|(s.stays?16u:0u));
    return s;
}
void WriteDefaultIni() {
    const auto path=fp::Paths::File(FP_INI);
    // CREATE_NEW cannot replace an existing configuration, including a simultaneous creation.
    HANDLE h=CreateFileW(path.c_str(),GENERIC_WRITE,FILE_SHARE_READ,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(h==INVALID_HANDLE_VALUE) return;
    DWORD written=0;const bool ok=WriteFile(h,kDefaultIni,DWORD(kDefaultIniSize),&written,nullptr) && written==kDefaultIniSize;
    CloseHandle(h);LOG(ok?"[ini] default written to %ls":"[ini] write incomplete at %ls; compiled defaults remain available",path.c_str());
}
bool RequiredGuard(const heilong::contract::Guard& g,const Settings& s) {
    return (strcmp(g.name,"NoFlyZones")==0 && s.zones) || (strcmp(g.name,"AbyssSummon")==0 && s.abyss) ||
        (strcmp(g.name,"TownFlight")==0 && s.town) || ((strcmp(g.name,"BlackstarStays")==0 || strcmp(g.name,"StartActionCaller")==0) && s.stays) ||
        (strcmp(g.name,"CeilingLoader")==0 && s.ceiling!=0);
}
bool Preflight(const Settings& s) {
    if(!heilong::damage::Preflight())return false;
    for(const auto& g:heilong::contract::guards) {
        if(!RequiredGuard(g,s))continue;
        unsigned char cur[64]={};
        if(!fp::mem::ReadBytes(fp::mem::Game().base+g.rva,cur,g.len) || memcmp(cur,g.bytes,g.len)!=0) {
            LOG_ERR("[guard] %s +0x%llX original %u bytes changed/unreadable; no features installed",g.name,(unsigned long long)g.rva,g.len);
            return false;
        }
    }
    return true;
}
bool StartFeatures(const Settings& s) {
    redmod::ProcessPatchGuard lock;
    if(!lock) {LOG_ERR("[guard] process patch mutex unavailable");return false;}
    if(!Preflight(s))return false;
    const auto patch=[](const fp::sig::BytePatch& p,unsigned bit) {
        if(!fp::sites::ApplyPatch(p.name,p.rva,p.orig,p.repl,p.len))return false;
        g_applied.fetch_or(bit);return true;
    };
    bool ok=true;
    if(s.zones)ok=patch(fp::sig::kPatch_NoFlyZones,2u)&&ok;
    if(s.abyss)ok=patch(fp::sig::kPatch_AbyssSummon,4u)&&ok;
    if(s.town)ok=patch(fp::sig::kPatch_TownFlight,8u)&&ok;
    if(s.stays) {
        if(fp::takeoff::Install())g_applied.fetch_or(16u);else ok=false;
    }
    if(ok && !heilong::damage::Install())ok=false;
    return ok;
}
void PollCeiling(const Settings& s) {
    if(g_reported)return;
    if(s.ceiling==0)g_reported=true;
    else {
        redmod::ProcessPatchGuard lock;
        if(!lock)return;
        if(fp::tables::Probe()) {
            g_reported=true;
            const int count=fp::tables::SetFlyingCeiling(s.ceiling<0?FLT_MAX:s.ceiling);
            if(count==1)g_applied.fetch_or(1u);
            else LOG_ERR("[ceiling] expected only Dragon written; Wyvern native; got %d",count);
        }
    }
    if(g_reported) {
        const unsigned enabled=g_enabled.load(),applied=g_applied.load();
        g_status.store(enabled==applied?3u:4u);
        LOG(enabled==applied?"[status] ready enabled=%u applied=%u":"[status] incomplete enabled=%u applied=%u",enabled,applied);
    }
}
DWORD WINAPI Worker(LPVOID) {
    fp::Log::Claim(FP_FILEBASE);
    wchar_t exe[32768]={};GetModuleFileNameW(nullptr,exe,_countof(exe));
    const wchar_t* leaf=wcsrchr(exe,L'\\');leaf=leaf?leaf+1:exe;
    if(_wcsicmp(leaf,L"CrimsonDesert.exe")!=0 || !heilong::host::supported_file(exe)) {
        LOG_ERR("[host] unsupported filename/SHA256; nothing changed");g_status.store(2);return 0;
    }
    wchar_t name[96]={};swprintf(name,_countof(name),L"Local\\REDMOD.HeiLong2.Instance.%lu",GetCurrentProcessId());
    g_instance=CreateMutexW(nullptr,FALSE,name);
    if(!g_instance || GetLastError()==ERROR_ALREADY_EXISTS) {LOG_ERR("[host] duplicate HeiLong2 instance refused");g_status.store(8);return 0;}
    HMODULE pinned=nullptr;
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,
                           reinterpret_cast<LPCWSTR>(&Worker),&pinned)) {g_status.store(7);return 0;}
    wchar_t traceName[96]{};swprintf(traceName,96,L"HeiLong2-load-crash-%lu.log",GetCurrentProcessId());
    const auto tracePath=fp::Paths::File(traceName);
    const bool traceReady=heilong::crashtrace::Start(tracePath.c_str());
    LOG(traceReady?"[load-trace] observing exceptions at %ls":"[load-trace] unavailable at %ls",tracePath.c_str());
    WriteDefaultIni();const Settings s=ReadSettings();
    LOG("[mod] %s %s; upstream 1.1.7; game 2976 verified; Deepstar-only scope; configuration %ls",FP_NAME,FP_VERSION,fp::Paths::File(FP_INI).c_str());
    if(!StartFeatures(s)) {g_status.store(5);return 0;}
    unsigned ticks=0;
    while(!g_stop.load()) {
        PollCeiling(s);heilong::damage::Report();
        if(!g_reported && ++ticks==60)LOG_ERR("[table] not ready after two minutes; continuing to wait without guessing");
        for(int i=0;i<4 && !g_stop.load();++i)Sleep(500);
    }
    return 0;
}
}
namespace fp::Mod {
void Initialize(HMODULE module) {
    g_status.store(1);fp::Paths::Init(module);
    if(fp::Paths::Dir().empty()) {g_status.store(6);return;}
    g_thread=CreateThread(nullptr,0,Worker,nullptr,0,nullptr);
    if(!g_thread)g_status.store(7);
}
void Shutdown(bool processExiting) {
    g_stop.store(true);
    // Successful game instances are pinned: removal is by DMM + a normal restart.
    if(processExiting) {fp::Log::Shutdown(true);return;}
    if(g_thread) {WaitForSingleObject(g_thread,3000);CloseHandle(g_thread);g_thread=nullptr;}
    fp::Log::Shutdown();
}
#ifdef HEILONG_TESTING
bool FixtureInitialize() {
    fp::Paths::Init(GetModuleHandleW(nullptr));if(fp::Paths::Dir().empty())return false;
    fp::Log::Claim(FP_FILEBASE);WriteDefaultIni();const auto s=ReadSettings();
    if(!StartFeatures(s)) {g_status.store(5);return false;}
    PollCeiling(s);return g_status.load()==3;
}
void FixtureRemove() {redmod::ProcessPatchGuard lock;if(lock){fp::farhook::RemoveAll();fp::sites::Remove();}fp::Log::Shutdown();}
#endif
}
extern "C" __declspec(dllexport) unsigned HeiLong2InitializationStatus() {return g_status.load();}
extern "C" __declspec(dllexport) unsigned HeiLong2EnabledFeatures() {return g_enabled.load();}
extern "C" __declspec(dllexport) unsigned HeiLong2AppliedFeatures() {return g_applied.load();}
extern "C" __declspec(dllexport) unsigned HeiLong2TakeoffRefusals() {return static_cast<unsigned>(fp::takeoff::Refusals());}
