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
template<class T> bool read(Memory& m,Address p,T& v){return m.read(p,&v,sizeof(v));}
bool ptr(Memory& m,Address p,Address& v){return read(m,p,v)&&v>=0x10000&&v<0x800000000000ULL;}
bool type(Memory& m,Address p,Address rva){Address vt{};return ptr(m,p,vt)&&vt==base+rva;}
bool resolve(Memory& m,survival::Owner& out){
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
    out={actor,root,entries,true,count};return true;
}
void on_commit(safetyhook::Context& ctx){
    if(!active.load(std::memory_order_acquire)||GetTickCount64()>=deadline.load())return;
    Memory m;survival::Owner owner;
    if(!resolve(m,owner))return;
    const Address entry=ctx.rcx;
    if(entry<owner.entries||(entry-owner.entries)%0x90||(entry-owner.entries)/0x90>=owner.count)return;
    unsigned char raw[0x30]{};if(!m.read(entry,raw,sizeof(raw)))return;
    survival::Resource resource;
    std::memcpy(&resource.type,raw,4);std::memcpy(&resource.current,raw+8,8);
    std::memcpy(&resource.maximum,raw+0x18,8);std::memcpy(&resource.extra,raw+0x20,8);
    std::memcpy(&resource.minimum,raw+0x28,8);
    survival::Owner fresh;
    if(!resolve(m,fresh)||fresh.actor!=owner.actor||fresh.root!=owner.root||fresh.entries!=owner.entries||fresh.count!=owner.count)return;
    auto requested=static_cast<std::int64_t>(ctx.r8);
    if(survival::replacement(owner,fresh.actor,entry,resource,{},requested)){
        if(ctx.r8!=static_cast<Address>(requested)){
            changes.fetch_add(1,std::memory_order_relaxed);
            if(resource.type==0)++health_changes;
            if(resource.type==22)++stamina_changes;
            if(resource.type==23)++spirit_changes;
        }
        ctx.r8=static_cast<Address>(requested);
    }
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
    constexpr unsigned char bytes[]={0x66,0x44,0x89,0x4c,0x24,0x20,0x48,0x89,0x54,0x24,0x10};
    unsigned char observed[sizeof(bytes)]{};
    if(!m.read(base+0xc4e6a80,observed,sizeof(observed))||std::memcmp(bytes,observed,sizeof(bytes)))return state=5;
    auto result=safetyhook::MidHook::create(reinterpret_cast<void*>(base+0xc4e6a80),on_commit);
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
BOOL WINAPI DllMain(HINSTANCE,DWORD,LPVOID){return TRUE;}
