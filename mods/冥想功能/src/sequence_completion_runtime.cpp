// Passively observes the existing root sequence terminal event. No submissions.
#include "observer_host.hpp"
#include "sequence_completion_observer.hpp"
#include "safetyhook.hpp"
#include <cstdio>
#include <string>

namespace {
using namespace meditation::sequence_completion;
using meditation::observer_host::Memory;
std::atomic<Dispatch> original{};
std::atomic<std::uint64_t> serial{},expiry{};
std::atomic_flag busy=ATOMIC_FLAG_INIT;
meditation::sequence_observer::Records<8,Record> records;
Address image_base{};
HANDLE log_file=INVALID_HANDLE_VALUE;
safetyhook::InlineHook* event_hook=nullptr;
void emit(const char* line){if(log_file!=INVALID_HANDLE_VALUE){DWORD done{};WriteFile(log_file,line,DWORD(std::strlen(line)),&done,nullptr);}}
void event(const char* name,std::uint64_t token=0){
    char line[200];std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"tick\":%llu,\"serial\":%llu}\n",name,
        static_cast<unsigned long long>(GetTickCount64()),static_cast<unsigned long long>(token));emit(line);
}
void flush(){
    for(unsigned i=0;i<8;++i)if(auto r=records.ready(i)){
        const auto& c=r->context;char listeners[513]{};
        for(unsigned n=0;n<r->listener_count*0x20;++n)std::snprintf(listeners+n*2,3,"%02x",r->listeners[n]);
        char line[1900];
        std::snprintf(line,sizeof(line),"{\"event\":\"sequence_terminal_dispatch\",\"serial\":%llu,\"tick\":%llu,\"thread\":%u,\"caller_rva\":\"0x%llx\",\"actor\":\"0x%llx\",\"manager\":\"0x%llx\",\"stage\":\"0x%llx\",\"stage_key\":\"0x%llx\",\"sequence_id\":%u,\"name\":\"%s\",\"player\":\"0x%llx\",\"callback\":\"0x%llx\",\"frame\":%d,\"end_frame\":%d,\"state\":%u,\"at_end\":%u,\"loop\":%u,\"waiting\":%u,\"listener_count\":%u,\"listeners\":\"%s\",\"after_read\":%s,\"after_player_id\":%u,\"after_state\":%u,\"after_active\":%u,\"stage_after_read\":%s,\"before_28b\":%u,\"after_28b\":%u,\"before_441\":%u,\"after_441\":%u}\n",
            static_cast<unsigned long long>(c.serial),static_cast<unsigned long long>(c.tick),c.thread,
            static_cast<unsigned long long>(c.caller-image_base),static_cast<unsigned long long>(c.actor),
            static_cast<unsigned long long>(c.manager),static_cast<unsigned long long>(c.stage),
            static_cast<unsigned long long>(c.stage_key),c.sequence_id,c.name.data(),
            static_cast<unsigned long long>(r->player),static_cast<unsigned long long>(r->callback),
            r->frame,r->end_frame,r->state,r->at_end,r->loop,r->waiting,r->listener_count,listeners,
            r->player_after_read?"true":"false",r->after_player_id,r->after_state,r->after_active,
            c.after_read?"true":"false",c.before_28b,c.after_28b,c.before_441,c.after_441);
        emit(line);records.consumed(i);
    }
}
std::uint64_t active(){auto v=serial.load(std::memory_order_acquire);return v&&GetTickCount64()<expiry.load(std::memory_order_acquire)?v:0;}
struct Guard{~Guard(){busy.clear(std::memory_order_release);}};
__attribute__((noinline)) Address observe(Address a,Address b,Address c,Address d){
    const auto next=original.load(std::memory_order_acquire);
    const auto caller=reinterpret_cast<Address>(__builtin_return_address(0));
    if(caller!=image_base+0x33e2138)return next(a,b,c,d);
    const auto token=active();if(!token||busy.test_and_set(std::memory_order_acquire))return next(a,b,c,d);
    Guard guard;Memory memory;Record record{};
    if(!eligible(memory,image_base,caller,a,b,record)||token!=active())return next(a,b,c,d);
    record.context.serial=token;record.context.tick=GetTickCount64();record.context.thread=GetCurrentThreadId();record.context.caller=caller;
    const auto result=next(a,b,c,d);after(memory,image_base,record);
    auto i=records.reserve();if(i!=decltype(records)::unavailable){records.writable(i)=record;records.publish(i);}else serial.store(0,std::memory_order_release);
    return result;
}
bool code(){
    // Exact prefix generated from the pinned project EXE before compilation.
    constexpr unsigned char expected[]={0x40,0x57,0x41,0x57,0x48,0x83,0xec,0x28,0x8b,0x41,0x08,0x48,0x8b,0xfa,0x4c,0x8b,0xf9,0x85,0xc0,0x0f,0x84,0x23,0x01,0x00,0x00,0x48,0x89,0x6c,0x24,0x48,0x83,0xe8};
    unsigned char actual[sizeof(expected)]{};Memory m;
    return m.read(image_base+0x26112a0,actual,sizeof(actual))&&std::memcmp(actual,expected,sizeof(actual))==0;
}
DWORD WINAPI worker(void* module){
    wchar_t path[32768]{},exe[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),path,32768)||!GetModuleFileNameW(nullptr,exe,32768))return 1;
    std::wstring folder(path);folder.resize(folder.find_last_of(L"\\/")+1);
    if(folder.rfind(L"E:\\RED MOD\\",0)!=0||folder.find(L"..")!=std::wstring::npos)return 2;
    auto config=folder+L"SequenceCompletion.ini";
    log_file=CreateFileW((folder+L"SequenceCompletion.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(log_file==INVALID_HANDLE_VALUE)return 3;event("loaded_no_hook_yet");
    if(GetPrivateProfileIntW(L"Observer",L"Enabled",0,config.c_str())!=1){event("disabled");return 4;}
    image_base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));
    std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)||!code()){event("unsupported_host_or_code");return 5;}
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x26112a0),&observe,safetyhook::InlineHook::StartDisabled);
    if(!made){event("hook_create_failed");return 6;}HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){event("pin_failed");return 7;}
    event_hook=new safetyhook::InlineHook(std::move(*made));original.store(event_hook->original<Dispatch>(),std::memory_order_release);
    if(!event_hook->enable()){event("enable_failed");return 8;}event("ready_passthrough");
    auto seen=GetPrivateProfileIntW(L"Observer",L"RequestSerial",0,config.c_str());
    for(;;){Sleep(50);flush();auto armed=serial.load(std::memory_order_acquire);
        if(armed&&!active()){serial.store(0,std::memory_order_release);event("expired",armed);}
        auto newer=GetPrivateProfileIntW(L"Observer",L"RequestSerial",seen,config.c_str());
        if(newer==seen)continue;seen=newer;serial.store(0,std::memory_order_release);
        if(!seen||GetPrivateProfileIntW(L"Observer",L"Capture",0,config.c_str())!=1){event("cancelled",seen);continue;}
        expiry.store(GetTickCount64()+120000,std::memory_order_release);serial.store(seen,std::memory_order_release);event("armed",seen);
    }
}
} // namespace
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,module,0,nullptr);if(t)CloseHandle(t);}return TRUE;
}
