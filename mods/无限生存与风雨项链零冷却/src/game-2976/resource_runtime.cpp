// Packaged resource runtime. External launcher explicitly starts this module.
// Start must be called explicitly after live preflight; no filesystem output.
#include "observer_host.hpp"
#include "resource_policy.hpp"
#include "controlled_actor.hpp"
#include "horse_resource.hpp"
#include "safetyhook.hpp"
#include "prepare_hook.hpp"
#include <atomic>
#include "runtime_config.hpp"
#include <new>
#include <cwchar>

namespace {
using survival::Address;
using meditation::observer_host::Memory;
Address base{};
survival::PreparationStatus preparation;
std::atomic<bool> active{};
HINSTANCE self_module{};std::atomic<unsigned> feature_mask{63};
std::atomic<unsigned> state{};
std::atomic<unsigned long long> changes{};
std::atomic<unsigned long long> deadline{},health_changes{},stamina_changes{},spirit_changes{};
safetyhook::MidHook* hook{}; // Remains resident until normal process exit.
safetyhook::MidHook* discovery_hook{};
safetyhook::MidHook* evaluation_hook{};
std::atomic<unsigned long long> evaluated_changes{};
std::atomic<Address> horse_server_root{};
std::atomic<unsigned long long> horse_discovered{},horse_commits{},horse_evaluations{},horse_rejected{};
std::atomic<unsigned> horse_reason{},horse_identity{};
thread_local survival::live::HorseCache horse_cache;
thread_local unsigned long long last_horse_scan{};
bool riding(auto& m,survival::live::Horse& h){
    unsigned reason{};auto now=GetTickCount64();bool scan=now-last_horse_scan>=100;
    bool ok=survival::live::mounted(m,base,horse_cache,h,reason,scan);
    if(scan)last_horse_scan=now;
    horse_reason=reason;horse_identity=ok?h.id:0;return ok;
}
std::atomic<Address> server_root{},server_client{};
std::atomic<unsigned long long> server_seen{},hook_calls{},owned_calls{};
template<class T> bool read(Memory& m,Address p,T& v){return m.read(p,&v,sizeof(v));}
bool ptr(Memory& m,Address p,Address& v){return read(m,p,v)&&v>=0x10000&&v<0x800000000000ULL;}
bool type(Memory& m,Address p,Address rva){Address vt{};return ptr(m,p,vt)&&vt==base+rva;}
bool resolve(Memory& m,survival::Owner& out,Address wanted=0){
    survival::live::ResourceRoot root;
    if(!survival::live::resource_owner(m,base,wanted,root))return false;
    out={root.actor,root.root,root.entries,true,root.count};return true;
}

void discover(safetyhook::Context& c){
    if(!active.load()||GetTickCount64()>=deadline)return;
    Memory m;survival::Owner owner;
    Address marker{},source_actor{};
    if(!ptr(m,c.rcx,marker)||!ptr(m,marker+8,source_actor)||!type(m,source_actor,0x5b1e2b0))return;
    if(!resolve(m,owner,c.rcx)){
        if(!(feature_mask.load()&survival::HorseStamina)||static_cast<std::uint16_t>(c.rdx)!=22)return;
        survival::live::Horse h;survival::live::ResourceRoot root;survival::live::HorseMemory hm;
        if(riding(hm,h)&&survival::live::horse_root(hm,base,h,c.rcx,root)){
            horse_server_root=root.root;++horse_discovered;
        }
        return;
    }
    server_client=owner.actor;server_root=owner.root;server_seen=GetTickCount64();
}
bool player_full_value(Address entry,std::int64_t& requested,std::int32_t& resource_type){
    Memory m;survival::Owner owner;
    if(!resolve(m,owner))return false;
    auto contains=[&](){return entry>=owner.entries&&(entry-owner.entries)%0x90==0&&(entry-owner.entries)/0x90<owner.count;};
    if(!contains()){
        if(server_client!=owner.actor||!resolve(m,owner,server_root.load())||!contains())return false;
    }
    ++owned_calls;
    unsigned char raw[0x30]{};if(!m.read(entry,raw,sizeof(raw)))return false;
    survival::Resource resource;
    std::memcpy(&resource.type,raw,4);std::memcpy(&resource.current,raw+8,8);
    std::memcpy(&resource.maximum,raw+0x18,8);std::memcpy(&resource.extra,raw+0x20,8);
    std::memcpy(&resource.minimum,raw+0x28,8);
    survival::Owner fresh;
    if(!resolve(m,fresh,owner.root)||fresh.actor!=owner.actor||fresh.root!=owner.root||fresh.entries!=owner.entries||fresh.count!=owner.count)return false;
    resource_type=resource.type;
    auto mask=feature_mask.load();
    return survival::replacement(owner,fresh.actor,entry,resource,{bool(mask&survival::Health),bool(mask&survival::Stamina),bool(mask&survival::Spirit)},requested);
}
bool full_value(Address entry,std::int64_t& requested,std::int32_t& resource_type,bool& horse){
    horse=false;
    if(player_full_value(entry,requested,resource_type))return true;
    if(!(feature_mask.load()&survival::HorseStamina))return false;
    survival::live::HorseMemory m;std::int32_t kind{};
    if(!survival::live::read(m,entry,kind)||kind!=22)return false;
    survival::live::Horse h;if(!riding(m,h))return false;
    if(survival::live::horse_value(m,base,h,0,entry,requested)
      ||(horse_server_root.load()&&survival::live::horse_value(m,base,h,horse_server_root.load(),entry,requested))){
        horse=true;resource_type=22;horse_reason=0;return true;
    }
    ++horse_rejected;horse_reason=7;return false;
}
void on_commit(safetyhook::Context& ctx){
    if(!active.load(std::memory_order_acquire)||GetTickCount64()>=deadline.load())return;
    ++hook_calls;
    auto requested=static_cast<std::int64_t>(ctx.r8);std::int32_t resource_type{};
    bool horse{};
    if(full_value(ctx.rcx,requested,resource_type,horse)){
        if(ctx.r8!=static_cast<Address>(requested)){
            changes.fetch_add(1,std::memory_order_relaxed);
            if(resource_type==0)++health_changes;
            if(resource_type==22){if(horse)++horse_commits;else ++stamina_changes;}
            if(resource_type==23)++spirit_changes;
        }
        ctx.r8=static_cast<Address>(requested);
    }
}
void on_evaluated(safetyhook::Context& ctx){
    if(!active.load(std::memory_order_acquire)||GetTickCount64()>=deadline.load())return;
    // At the common epilogue: RBX is the verified resource record, RDI is
    // the caller's result buffer. Do not rewrite stored resource fields here.
    std::int64_t requested{},previous{};std::int32_t resource_type{};
    bool horse{};if(!full_value(ctx.rbx,requested,resource_type,horse))return;
    Memory m;if(!read(m,ctx.rdi,previous)||previous==requested)return;
    SIZE_T written{};
    if(WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(ctx.rdi),&requested,sizeof(requested),&written)&&written==sizeof(requested)){++evaluated_changes;if(horse)++horse_evaluations;}
}
}
extern "C" __declspec(dllexport) DWORD WINAPI StartMod(void*){
    feature_mask=survival::load_config(self_module);
 unsigned expected=0;if(!state.compare_exchange_strong(expected,1)){
        if(state==2){deadline=std::numeric_limits<unsigned long long>::max();active=true;}
        return state.load();
    }
    wchar_t path[32768]{};
    if(!GetModuleFileNameW(nullptr,path,32768))return state=3;
    const wchar_t* leaf=std::wcsrchr(path,L'\\');leaf=leaf?leaf+1:path;
    if(_wcsicmp(leaf,L"CrimsonDesert.exe")||!meditation::observer_host::supported_file(path))return state=3;
    base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));
    Memory m;survival::Owner owner;if(!resolve(m,owner))return state=4;
    // Refuse the entire candidate unless all three live record identities agree.
    unsigned found[3]{};
    for(unsigned i=0;i<owner.count;++i){
        const Address entry=owner.entries+i*0x90;
        unsigned char raw[0x30]{};if(!m.read(entry,raw,sizeof(raw)))return state=7;
        survival::Resource r;std::memcpy(&r.type,raw,4);std::memcpy(&r.current,raw+8,8);
        std::memcpy(&r.maximum,raw+0x18,8);std::memcpy(&r.extra,raw+0x20,8);std::memcpy(&r.minimum,raw+0x28,8);
        std::int64_t value{};
        if(r.type!=0&&r.type!=22&&r.type!=23)continue;
        if(!survival::replacement(owner,owner.actor,entry,r,{},value))return state=7;
        ++found[r.type==0?0:r.type==22?1:2];
    }
    if(found[0]!=1||found[1]!=1||found[2]!=1)return state=7;
    // Entry before clamping and threshold notifications, not the final store.
    constexpr unsigned char bytes[]={0x53,0x55,0x56,0x57,0x41,0x56};
    unsigned char observed[sizeof(bytes)]{};
    if(!m.read(base+0xc7efdeb,observed,sizeof(observed))||std::memcmp(bytes,observed,sizeof(bytes)))return state=5;
    constexpr unsigned char discover_bytes[]={0x48,0x89,0x5c,0x24,0x8};
    unsigned char discovery_observed[sizeof(discover_bytes)]{};
    if(!m.read(base+0x17adcc0,discovery_observed,sizeof(discover_bytes))||std::memcmp(discover_bytes,discovery_observed,sizeof(discover_bytes)))return state=5;
    constexpr unsigned char evaluation_bytes[]={0x48,0x8b,0x5c,0x24,0x38};
    unsigned char evaluation_observed[5]{};
    if(!m.read(base+0x17b4193,evaluation_observed,5)||std::memcmp(evaluation_bytes,evaluation_observed,5))return state=5;
    auto discovery=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(base+0x17adcc0),discover_bytes,5,[&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x17adcc0),discover,safetyhook::MidHook::StartDisabled);},preparation,1);
    if(!discovery||discovery->original_bytes().size()!=5)return state=6;
    discovery_hook=new safetyhook::MidHook(std::move(*discovery));
    auto evaluation=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(base+0x17b4193),evaluation_bytes,5,[&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x17b4193),on_evaluated,safetyhook::MidHook::StartDisabled);},preparation,2);
    if(!evaluation||evaluation->original_bytes().size()!=5)return state=6;
    evaluation_hook=new safetyhook::MidHook(std::move(*evaluation));
    auto result=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(base+0xc7efdeb),bytes,6,[&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0xc7efdeb),on_commit,safetyhook::MidHook::StartDisabled);},preparation,3);
    if(!result||result->original_bytes().size()!=6)return state=6;
    hook=new(std::nothrow) safetyhook::MidHook(std::move(*result));
    if(!hook)return state=6;
    if(!discovery_hook->enable()||!evaluation_hook->enable()||!hook->enable())return state=6;
    deadline=std::numeric_limits<unsigned long long>::max();active=true;return state=2;
}
extern "C" __declspec(dllexport) DWORD WINAPI StopMod(void*){active=false;return 0;}
extern "C" __declspec(dllexport) DWORD WINAPI ModState(void*){return state.load();}
extern "C" __declspec(dllexport) DWORD WINAPI ModChanges(void*){return static_cast<DWORD>(changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI HealthChanges(void*){return static_cast<DWORD>(health_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI StaminaChanges(void*){return static_cast<DWORD>(stamina_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI SpiritChanges(void*){return static_cast<DWORD>(spirit_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI HookCalls(void*){return static_cast<DWORD>(hook_calls.load());}
extern "C" __declspec(dllexport) DWORD WINAPI OwnedCalls(void*){return static_cast<DWORD>(owned_calls.load());}
extern "C" __declspec(dllexport) DWORD WINAPI EvaluatedChanges(void*){return static_cast<DWORD>(evaluated_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI LegacyRemainingMilliseconds(void*){auto now=GetTickCount64();auto end=deadline.load();return active&&end>now?static_cast<DWORD>(end-now):0;}
extern "C" __declspec(dllexport) DWORD WINAPI EnabledFlags(void*){return feature_mask;}
extern "C" __declspec(dllexport) DWORD WINAPI ModActive(void*){return active.load();}
extern "C" __declspec(dllexport) DWORD WINAPI ResourcesPreparationStage(){return preparation.stage;}
extern "C" __declspec(dllexport) DWORD WINAPI ResourcesPreparationAttempt(){return preparation.attempt;}
extern "C" __declspec(dllexport) DWORD WINAPI ResourcesPreparationError(){return preparation.error;}
extern "C" BOOL WINAPI DllMain(HINSTANCE module,DWORD why,LPVOID){if(why==DLL_PROCESS_ATTACH)self_module=module;return TRUE;}

extern "C" __declspec(dllexport) DWORD WINAPI HorseStaminaDiscoveries(){return static_cast<DWORD>(horse_discovered.load());}
extern "C" __declspec(dllexport) DWORD WINAPI HorseStaminaCommits(){return static_cast<DWORD>(horse_commits.load());}
extern "C" __declspec(dllexport) DWORD WINAPI HorseStaminaEvaluations(){return static_cast<DWORD>(horse_evaluations.load());}
extern "C" __declspec(dllexport) DWORD WINAPI HorseStaminaRejected(){return static_cast<DWORD>(horse_rejected.load());}
extern "C" __declspec(dllexport) DWORD WINAPI HorseStaminaReason(){return horse_reason.load();}
extern "C" __declspec(dllexport) DWORD WINAPI HorseStaminaIdentity(){return horse_identity.load();}
