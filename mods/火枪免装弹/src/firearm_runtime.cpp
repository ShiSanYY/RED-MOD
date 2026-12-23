#include "observer_host.hpp"
#include "reload_policy.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <cstdio>
#include <string>

namespace {
using Address=std::uintptr_t;
using Function=float(*)(Address,float,float,float,Address);
using meditation::observer_host::Memory;
std::atomic<Function> original{};
std::atomic<Address> upper_slot{},user_actor{},controlled_actor{};
std::atomic<unsigned> mode{};
std::atomic<std::uint64_t> expiry{},matches{},changed{},invalid{},last_index{};
std::atomic<float> last_elapsed{},last_delta{},last_speed{},last_result{},last_duration{};
Address base{};safetyhook::InlineHook* hook{};HANDLE logfile=INVALID_HANDLE_VALUE;
template<class T> bool read(Memory& m,Address p,T& v){return m.read(p,&v,sizeof(v));}
bool ptr(Memory& m,Address p,Address& v){return read(m,p,v)&&v>=0x10000;}
bool text(Memory& m,Address package,const char* expected){
    Address wrapper{},chars{};char name[128]{};
    return ptr(m,package+0x18,wrapper)&&ptr(m,wrapper,chars)&&m.read(chars,name,sizeof(name))
        &&std::memchr(name,0,sizeof(name))&&std::strcmp(name,expected)==0;
}
bool current_slot(Address& user,Address& actor,Address& slot){
    Memory m;Address world{},manager{},components{},controller{},control{},holder{};
    return ptr(m,base+0x6c29760,world)&&ptr(m,world+0x30,manager)&&ptr(m,manager+0x58,user)
        &&ptr(m,user+0xd8,actor)&&ptr(m,actor+0x68,components)&&ptr(m,components+8*8,controller)
        &&ptr(m,controller+0xe8,control)&&ptr(m,control+0x88,holder)&&ptr(m,holder+0x88,slot);
}
bool eligible(Address reference,std::uint32_t& index,float& duration){
    const auto slot=upper_slot.load(std::memory_order_acquire);
    if(!slot||reference!=slot+0x18)return false;
    Memory m;Address user=user_actor.load(),actor=controlled_actor.load(),current{},package{},context{},state{},state_owner{},state_context{},config{},table{},listed{};
    std::uint16_t animation[2]{};
    if(!ptr(m,user+0xd8,current)||current!=actor||!ptr(m,slot,package)||!ptr(m,slot+0x10,context)
       ||!ptr(m,reference,state)||!ptr(m,state+0x10,state_owner)||state_owner!=package
       ||!ptr(m,state+0x18,state_context)||state_context!=context||!ptr(m,state+0x38,config)
       ||!read(m,context+0x54,index)||!m.read(config+0x90,animation,sizeof(animation))
       ||!firearm::reload_entry(index,animation[0],animation[1])||!read(m,config+4,duration))return false;
    if(!text(m,package,"upperaction/1_pc/2_phw/sub_pistol_upper")||!ptr(m,package+0x238,table)
       ||!ptr(m,table+index*8,listed)||listed!=state)return false;
    Address fresh_user{},fresh_actor{},fresh_slot{};
    return current_slot(fresh_user,fresh_actor,fresh_slot)&&fresh_user==user&&fresh_actor==actor&&fresh_slot==slot
        &&ptr(m,reference,current)&&current==state;
}
__attribute__((noinline)) float step(Address reference,float elapsed,float delta,float speed,Address remainder){
    const auto error=GetLastError();const auto next=original.load(std::memory_order_acquire);
    const auto active=mode.load(std::memory_order_acquire);
    if(!active||GetTickCount64()>=expiry.load(std::memory_order_acquire)
       ||Address(__builtin_return_address(0))!=base+0x226fbfd){SetLastError(error);return next(reference,elapsed,delta,speed,remainder);}
    std::uint32_t index{};float duration{};
    if(!eligible(reference,index,duration)){SetLastError(error);return next(reference,elapsed,delta,speed,remainder);}
    const float adjusted=firearm::trial_speed(active,elapsed,delta,speed,duration);
    matches.fetch_add(1,std::memory_order_relaxed);last_index.store(index);last_elapsed.store(elapsed);
    last_delta.store(delta);last_speed.store(speed);last_duration.store(duration);
    if(adjusted!=speed)changed.fetch_add(1,std::memory_order_relaxed);
    SetLastError(error);const float result=next(reference,elapsed,delta,adjusted,remainder);
    const auto after=GetLastError();last_result.store(result);if(!std::isfinite(result))invalid.fetch_add(1);
    SetLastError(after);return result;
}
void emit(const char* event){
    if(logfile==INVALID_HANDLE_VALUE)return;
    char line[700];const auto n=std::snprintf(line,sizeof(line),
        "{\"event\":\"%s\",\"pid\":%lu,\"tick\":%llu,\"mode\":%u,\"matches\":%llu,\"changed\":%llu,\"invalid_results\":%llu,\"last_index\":%llu,\"elapsed\":%.9g,\"delta\":%.9g,\"speed\":%.9g,\"duration\":%.9g,\"result\":%.9g}\n",
        event,(unsigned long)GetCurrentProcessId(),(unsigned long long)GetTickCount64(),mode.load(),
        (unsigned long long)matches.load(),(unsigned long long)changed.load(),(unsigned long long)invalid.load(),
        (unsigned long long)last_index.load(),double(last_elapsed.load()),double(last_delta.load()),double(last_speed.load()),double(last_duration.load()),double(last_result.load()));
    if(n>0&&n<int(sizeof(line))){DWORD done{};WriteFile(logfile,line,DWORD(n),&done,nullptr);}
}
bool code(Address rva,const char* expected){
    std::uint8_t bytes[32]{},actual[32]{};if(std::strlen(expected)!=64)return false;
    for(unsigned i=0;i<32;++i){unsigned v{};if(std::sscanf(expected+i*2,"%2x",&v)!=1)return false;bytes[i]=std::uint8_t(v);}
    Memory m;return m.read(base+rva,actual,32)&&std::memcmp(actual,bytes,32)==0;
}
DWORD WINAPI worker(void* module){
    wchar_t path[32768]{},exe[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),path,32768)||!GetModuleFileNameW(nullptr,exe,32768))return 1;
    std::wstring folder(path);folder.resize(folder.find_last_of(L"\\/")+1);
    if(folder!=L"E:\\RED MOD\\mods\\\u706b\u67aa\u514d\u88c5\u5f39\\build\\trial-v1\\")return 2;
    const auto config=folder+L"FirearmReload.ini";
    logfile=CreateFileW((folder+L"FirearmReload.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(logfile==INVALID_HANDLE_VALUE)return 3;emit("loaded_no_hook_yet");
    base=Address(GetModuleHandleW(nullptr));std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
       ||!code(0x1eb7ee0,"488bc4574881ec80000000c5f82978d8c5782950a8c5c057ffc5f82ffbc57829")){
        emit("unsupported_host_or_code");return 4;
    }
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x1eb7ee0),&step,safetyhook::InlineHook::StartDisabled);
    if(!made){emit("hook_create_failed");return 5;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){
        emit("pin_failed");return 6;
    }
    hook=new safetyhook::InlineHook(std::move(*made));original.store(hook->original<Function>(),std::memory_order_release);
    if(!hook->enable()){emit("hook_enable_failed");return 7;}
    emit("ready_passthrough");unsigned seen=GetPrivateProfileIntW(L"Trial",L"Serial",0,config.c_str());unsigned ticks{};
    for(;;){
        Sleep(50);Address user{},actor{},slot{};
        if(current_slot(user,actor,slot)){user_actor.store(user);controlled_actor.store(actor);upper_slot.store(slot,std::memory_order_release);}
        else upper_slot.store(0,std::memory_order_release);
        if(mode.load()&&GetTickCount64()>=expiry.load()){mode.store(0);emit("expired_passthrough");}
        unsigned newer=GetPrivateProfileIntW(L"Trial",L"Serial",seen,config.c_str());
        if(newer!=seen){
            seen=newer;mode.store(0,std::memory_order_release);
            const unsigned desired=GetPrivateProfileIntW(L"Trial",L"Mode",0,config.c_str());
            if(desired==1||desired==2){expiry.store(GetTickCount64()+60000);mode.store(desired,std::memory_order_release);emit("armed_60_seconds");}
            else emit("cancelled_passthrough");
        }
        if(++ticks%20==0&&mode.load())emit("stats");
    }
}
}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,module,0,nullptr);if(t)CloseHandle(t);}return TRUE;
}
