// Resource-only research candidate. NO automatic initialization or deployment.
// Start must be called explicitly after live preflight; no filesystem output.
#include "observer_host.hpp"
#include "resource_policy.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <new>
#include <cwchar>

namespace {
using survival::Address;
using meditation::observer_host::Memory;
Address base{};
std::atomic<bool> active{};
std::atomic<unsigned> state{};
std::atomic<unsigned long long> changes{};
std::atomic<unsigned long long> deadline{},health_changes{},stamina_changes{},spirit_changes{};
safetyhook::MidHook* hook{}; // Remains resident until normal process exit.
safetyhook::MidHook* discovery_hook{};
safetyhook::MidHook* evaluation_hook{};
std::atomic<unsigned long long> evaluated_changes{};
std::atomic<Address> server_root{},server_client{};
std::atomic<unsigned long long> server_seen{},hook_calls{},owned_calls{};
template<class T> bool read(Memory& m,Address p,T& v){return m.read(p,&v,sizeof(v));}
bool ptr(Memory& m,Address p,Address& v){return read(m,p,v)&&v>=0x10000&&v<0x800000000000ULL;}
bool type(Memory& m,Address p,Address rva){Address vt{};return ptr(m,p,vt)&&vt==base+rva;}
bool resolve(Memory& m,survival::Owner& out,Address wanted=0){
    Address world{},manager{},user{},actor{},table{},status{},root{},entries{},back{};
    if(!ptr(m,base+0x6c29760,world)||!ptr(m,world+0x30,manager)||!type(m,manager,0x54a4440)
       ||!ptr(m,manager+0x58,user)||!type(m,user,0x54a3b68)||!ptr(m,user+0xd8,actor)
       ||!type(m,actor,0x54748e8)||!ptr(m,actor+0x68,table)||!ptr(m,table+0x20,status)
       ||!type(m,status,0x547c218)||!ptr(m,status+0x18,root)||!ptr(m,root,back)||back!=status
       ||!ptr(m,root+0x58,entries))return false;
    std::uint32_t count{},fresh_count{};
    if(!read(m,root+0x60,count)||count<3||count>64)return false;
    Address fresh{};
    if(!ptr(m,user+0xd8,fresh)||fresh!=actor||!ptr(m,actor+0x68,fresh)||fresh!=table
       ||!ptr(m,table+0x20,fresh)||fresh!=status||!ptr(m,status+0x18,fresh)||fresh!=root
       ||!ptr(m,root+0x58,fresh)||fresh!=entries||!read(m,root+0x60,fresh_count)||fresh_count!=count)return false;
    if(wanted&&wanted!=root){
        Address source_marker{},source_actor{},source_table{},source_root{},source_vtable{};
        std::uint32_t client_id{},source_id{};
        if(!read(m,actor+0x60,client_id)||!client_id||!ptr(m,wanted,source_marker)
          ||!ptr(m,source_marker+8,source_actor)||!ptr(m,source_actor,source_vtable)||source_vtable!=base+0x5a02828
          ||!read(m,source_actor+0x60,source_id)||source_id!=client_id
          ||!ptr(m,source_actor+0x68,source_table)||!ptr(m,source_table+0x20,fresh)||fresh!=source_marker
          ||!ptr(m,source_marker+0x18,source_root)||source_root!=wanted
          ||!ptr(m,source_root+0x58,entries)||!read(m,source_root+0x60,count)||count<3||count>64
          ||!ptr(m,user+0xd8,fresh)||fresh!=actor)return false;
        root=source_root;
    }
    out={actor,root,entries,true,count};return true;
}
void discover(safetyhook::Context& c){
    if(!active.load()||GetTickCount64()>=deadline)return;
    Memory m;survival::Owner owner;
    Address marker{},source_actor{};
    if(!ptr(m,c.rsi,marker)||!ptr(m,marker+8,source_actor)||!type(m,source_actor,0x5a02828))return;
    if(!resolve(m,owner,c.rsi))return;
    server_client=owner.actor;server_root=owner.root;server_seen=GetTickCount64();
}
bool full_value(Address entry,std::int64_t& requested,std::int32_t& resource_type){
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
    return survival::replacement(owner,fresh.actor,entry,resource,{},requested);
}
void on_commit(safetyhook::Context& ctx){
    if(!active.load(std::memory_order_acquire)||GetTickCount64()>=deadline.load())return;
    ++hook_calls;
    auto requested=static_cast<std::int64_t>(ctx.r8);std::int32_t resource_type{};
    if(full_value(ctx.rcx,requested,resource_type)){
        if(ctx.r8!=static_cast<Address>(requested)){
            changes.fetch_add(1,std::memory_order_relaxed);
            if(resource_type==0)++health_changes;
            if(resource_type==22)++stamina_changes;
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
    if(!full_value(ctx.rbx,requested,resource_type))return;
    Memory m;if(!read(m,ctx.rdi,previous)||previous==requested)return;
    SIZE_T written{};
    if(WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(ctx.rdi),&requested,sizeof(requested),&written)&&written==sizeof(requested))++evaluated_changes;
}
}
extern "C" __declspec(dllexport) DWORD WINAPI StartResourceTrial(void*){
    unsigned expected=0;if(!state.compare_exchange_strong(expected,1)){
        if(state==2){deadline=GetTickCount64()+300000;active=true;}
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
    if(!m.read(base+0xc4e6a8b,observed,sizeof(observed))||std::memcmp(bytes,observed,sizeof(bytes)))return state=5;
    constexpr unsigned char discover_bytes[]={0x48,0x8d,0x04,0xd2,0x48,0xc1,0xe0,0x04};
    unsigned char discovery_observed[sizeof(discover_bytes)]{};
    if(!m.read(base+0x17181af,discovery_observed,sizeof(discover_bytes))||std::memcmp(discover_bytes,discovery_observed,sizeof(discover_bytes)))return state=5;
    constexpr unsigned char evaluation_bytes[]={0x48,0x8b,0x5c,0x24,0x38};
    unsigned char evaluation_observed[5]{};
    if(!m.read(base+0x171e613,evaluation_observed,5)||std::memcmp(evaluation_bytes,evaluation_observed,5))return state=5;
    auto discovery=safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x17181af),discover);
    if(!discovery)return state=6;
    discovery_hook=new safetyhook::MidHook(std::move(*discovery));
    auto evaluation=safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x171e613),on_evaluated);
    if(!evaluation)return state=6;
    evaluation_hook=new safetyhook::MidHook(std::move(*evaluation));
    auto result=safetyhook::MidHook::create(reinterpret_cast<void*>(base+0xc4e6a8b),on_commit);
    if(!result)return state=6;
    hook=new(std::nothrow) safetyhook::MidHook(std::move(*result));
    if(!hook)return state=6;
    deadline=GetTickCount64()+300000;active=true;return state=2;
}
extern "C" __declspec(dllexport) DWORD WINAPI StopResourceTrial(void*){active=false;return 0;}
extern "C" __declspec(dllexport) DWORD WINAPI ResourceTrialState(void*){return state.load();}
extern "C" __declspec(dllexport) DWORD WINAPI ResourceTrialChanges(void*){return static_cast<DWORD>(changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI HealthChanges(void*){return static_cast<DWORD>(health_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI StaminaChanges(void*){return static_cast<DWORD>(stamina_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI SpiritChanges(void*){return static_cast<DWORD>(spirit_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI HookCalls(void*){return static_cast<DWORD>(hook_calls.load());}
extern "C" __declspec(dllexport) DWORD WINAPI OwnedCalls(void*){return static_cast<DWORD>(owned_calls.load());}
extern "C" __declspec(dllexport) DWORD WINAPI EvaluatedChanges(void*){return static_cast<DWORD>(evaluated_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI TrialRemainingMilliseconds(void*){auto now=GetTickCount64();auto end=deadline.load();return active&&end>now?static_cast<DWORD>(end-now):0;}
BOOL WINAPI DllMain(HINSTANCE,DWORD,LPVOID){return TRUE;}
