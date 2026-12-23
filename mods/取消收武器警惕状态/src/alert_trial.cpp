#include "observer_host.hpp"
#include "native_bridge.hpp"
#include "trial_evidence.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <cstdio>
#include <string>
extern "C" {void* alert_original_entry{};}
namespace {
using A=std::uintptr_t;
using meditation::observer_host::Memory;
A base{};
std::atomic<unsigned> mode{};
std::atomic<std::uint64_t> expiry{},enters{},leaves{},blocked{},exited{},rejected{};
std::atomic<A> last_caller{},last_state{};
HANDLE logfile=INVALID_HANDLE_VALUE;
safetyhook::InlineHook* hook{};
template<class T> bool read(Memory& m,A p,T& v){return m.read(p,&v,sizeof(v));}
bool ptr(Memory& m,A p,A& v){return read(m,p,v)&&v>=0x10000;}
bool basic_name(Memory& m,A package){
    A wrapper{},chars{};char name[128]{};
    return ptr(m,package+0x18,wrapper)&&ptr(m,wrapper,chars)&&m.read(chars,name,sizeof(name))
        &&std::memchr(name,0,sizeof(name))&&std::strcmp(name,"upperaction/1_pc/1_phm/basic_upper")==0;
}
bool published(Memory& m,A expected_holder,A& package,A& state){
    A world{},manager{},user{},actor{},table{},controller{},control{},holder{},slot{},owner{},vt{};
    return ptr(m,base+0x6c29760,world)&&ptr(m,world+0x30,manager)&&ptr(m,manager+0x58,user)
        &&ptr(m,user+0xd8,actor)&&ptr(m,actor+0x68,table)&&ptr(m,table+0x40,controller)
        &&ptr(m,controller+0xe8,control)&&ptr(m,control+0x88,holder)&&holder==expected_holder
        &&ptr(m,holder,vt)&&vt==base+0x54a35d8&&ptr(m,holder+8,owner)&&owner==actor
        &&ptr(m,holder+0x88,slot)&&ptr(m,slot,package)&&basic_name(m,package)
        &&ptr(m,slot+0x18,state)&&ptr(m,state+0x10,owner)&&owner==package;
}
template<std::size_t N> bool guards(Memory& m,A package,const alert::Guard (&list)[N]){
    A words{},indices{};unsigned size{},count{};
    if(!ptr(m,package+0x110,words)||!ptr(m,package+0x128,indices)
       ||!read(m,package+0x118,size)||size!=0x2558||!read(m,package+0x120,count)||count!=0x656)return false;
    for(const auto& g:list){
        std::uint16_t index{};unsigned char bytes[32]{};
        if(!read(m,indices+g.index*2,index)||unsigned(index)*4!=g.offset
           ||!m.read(words+g.offset,bytes,g.size)||std::memcmp(bytes,g.bytes,g.size))return false;
    }
    return true;
}
void before(alert::BridgeFrame* f) noexcept {
    const unsigned active=mode.load(std::memory_order_relaxed);
    if(!active||GetTickCount64()>=expiry.load())return;
    Memory m;struct Span{unsigned start,count;A data,strings;} span{};
    if(!read(m,f->rsi,span))return;
    const bool entering=span.start==752&&span.count==12;
    const bool leaving=span.start==1204&&span.count==11;
    if(!entering&&!leaving)return;
    unsigned char channel{};A package{},state{},return_address{},metadata{};
    const A native_stack=A(&f->return_address);
    if(!read(m,native_stack+0x68,return_address)||!read(m,native_stack+0x80,metadata))return;
    const A caller=return_address-base;
    const bool allowed=caller==0x2273bf0||caller==0x2273e1a||caller==0x2273ffb
        ||caller==0x22740f1||caller==0x2274a3a||caller==0x2274cca;
    if(!allowed||!read(m,metadata,channel)||channel!=0
       ||!published(m,f->r12,package,state)||span.data!=package+0x110||span.strings!=package+0x20
       ||!(entering?guards(m,package,alert::enter_guards):guards(m,package,alert::leave_guards))){++rejected;return;}
    last_caller.store(caller);last_state.store(state);
    if(entering)++enters;else ++leaves;
    if(active!=2)return;
    // Original evaluation and its bookkeeping already completed. Only AL changes.
    f->rax=(f->rax&~std::uint64_t(255))|(entering?1:0);
    if(entering)++blocked;else ++exited;
}
void emit(const char* event){
    if(logfile==INVALID_HANDLE_VALUE)return;
    char line[600];int n=std::snprintf(line,sizeof(line),
        "{\"event\":\"%s\",\"pid\":%lu,\"tick\":%llu,\"mode\":%u,\"enter\":%llu,\"leave\":%llu,\"blocked\":%llu,\"exit\":%llu,\"rejected\":%llu,\"caller\":%llu,\"state\":%llu}\n",
        event,(unsigned long)GetCurrentProcessId(),(unsigned long long)GetTickCount64(),mode.load(),
        (unsigned long long)enters.load(),(unsigned long long)leaves.load(),(unsigned long long)blocked.load(),
        (unsigned long long)exited.load(),(unsigned long long)rejected.load(),
        (unsigned long long)last_caller.load(),(unsigned long long)last_state.load());
    if(n>0&&n<int(sizeof(line))){DWORD done{};WriteFile(logfile,line,DWORD(n),&done,nullptr);}
}
DWORD WINAPI worker(void* module){
    wchar_t path[32768]{},exe[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),path,32768)||!GetModuleFileNameW(nullptr,exe,32768))return 1;
    std::wstring folder(path);folder.resize(folder.find_last_of(L"\\/")+1);
    if(folder!=L"E:\\RED MOD\\mods\\取消收武器警惕状态\\build\\trial-v1\\")return 2;
    const auto config=folder+L"SheathedAlert.ini";
    logfile=CreateFileW((folder+L"SheathedAlert.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(logfile==INVALID_HANDLE_VALUE)return 3;
    emit("loaded_no_hook_yet");base=A(GetModuleHandleW(nullptr));Memory m;unsigned char code[32]{};
    std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
       ||!m.read(base+0x2372df6,code,32)||std::memcmp(code,alert::entry_code,32)){
        emit("unsupported_host_or_code");return 4;
    }
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x2372df6),&alert_bridge_entry,safetyhook::InlineHook::StartDisabled);
    if(!made){emit("hook_create_failed");return 5;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){
        emit("pin_failed");return 6;
    }
    hook=new safetyhook::InlineHook(std::move(*made));alert_original_entry=hook->original<void*>();
    if(!hook->enable()){emit("hook_enable_failed");return 7;}
    emit("ready_passthrough");unsigned seen=GetPrivateProfileIntW(L"Trial",L"Serial",0,config.c_str()),ticks{};
    for(;;){
        Sleep(50);
        if(mode.load()&&GetTickCount64()>=expiry.load()){mode.store(0);emit("expired_passthrough");}
        unsigned newer=GetPrivateProfileIntW(L"Trial",L"Serial",seen,config.c_str());
        if(newer!=seen){
            seen=newer;mode.store(0);
            unsigned desired=GetPrivateProfileIntW(L"Trial",L"Mode",0,config.c_str());
            if(desired==1||desired==2){expiry.store(GetTickCount64()+300000);mode.store(desired);emit("armed_300_seconds");}
            else emit("cancelled_passthrough");
        }
        if(++ticks%20==0&&mode.load())emit("stats");
    }
}
}
extern "C" void alert_before_step(alert::BridgeFrame* f) noexcept {before(f);}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,module,0,nullptr);if(t)CloseHandle(t);}return TRUE;
}
