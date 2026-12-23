// Observes original update/end calls. Never constructs or submits a sequence.
#include "observer_host.hpp"
#include "sequence_lifecycle_observer.hpp"
#include "safetyhook.hpp"
#include <cstdio>
#include <string>

namespace {
using namespace meditation::sequence_lifecycle;
using meditation::observer_host::Memory;
std::atomic<Tick> original_tick{};
std::atomic<End> original_end{};
std::atomic<std::uint64_t> serial{},expiry{};
std::atomic<std::uint64_t> sampled_tick_serial{};
std::atomic_flag busy=ATOMIC_FLAG_INIT;
meditation::sequence_observer::Records<16,Record> records;
Address image_base{};
HANDLE log_file=INVALID_HANDLE_VALUE;
safetyhook::InlineHook* tick_hook=nullptr;
safetyhook::InlineHook* end_hook=nullptr;
void emit(const char* line) {
    if(log_file!=INVALID_HANDLE_VALUE){DWORD done{};WriteFile(log_file,line,DWORD(std::strlen(line)),&done,nullptr);}
}
void event(const char* name,std::uint64_t token=0) {
    char line[200];std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"tick\":%llu,\"serial\":%llu}\n",name,
        static_cast<unsigned long long>(GetTickCount64()),static_cast<unsigned long long>(token));emit(line);
}
void flush() {
    for(unsigned i=0;i<16;++i)if(auto r=records.ready(i)){
        char line[1100];
        std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"serial\":%llu,\"tick\":%llu,\"thread\":%u,\"caller_rva\":\"0x%llx\",\"system\":\"0x%llx\",\"actor\":\"0x%llx\",\"manager\":\"0x%llx\",\"stage\":\"0x%llx\",\"stage_key\":\"0x%llx\",\"sequence_id\":%u,\"name\":\"%s\",\"delta1\":%.9g,\"delta2\":%.9g,\"before_28b\":%u,\"after_28b\":%u,\"before_441\":%u,\"after_441\":%u,\"after_read\":%s}\n",
            r->end?"stage_callback_28":"sequence_update_return",static_cast<unsigned long long>(r->serial),
            static_cast<unsigned long long>(r->tick),r->thread,static_cast<unsigned long long>(r->caller-image_base),
            static_cast<unsigned long long>(r->system),static_cast<unsigned long long>(r->actor),
            static_cast<unsigned long long>(r->manager),static_cast<unsigned long long>(r->stage),
            static_cast<unsigned long long>(r->stage_key),r->sequence_id,r->name.data(),double(r->delta1),double(r->delta2),
            r->before_28b,r->after_28b,r->before_441,r->after_441,r->after_read?"true":"false");
        emit(line);records.consumed(i);
    }
}
std::uint64_t active() {
    auto value=serial.load(std::memory_order_acquire);
    return value&&GetTickCount64()<expiry.load(std::memory_order_acquire)?value:0;
}
struct Guard {~Guard(){busy.clear(std::memory_order_release);}};
void publish(Record& record) {
    auto i=records.reserve();if(i==decltype(records)::unavailable){serial.store(0,std::memory_order_release);return;}
    records.writable(i)=record;records.publish(i);
}
__attribute__((noinline)) void observe_tick(Address system,float delta1,float delta2) {
    original_tick.load(std::memory_order_acquire)(system,delta1,delta2);
    const auto token=active();
    if(!token||sampled_tick_serial.load(std::memory_order_acquire)==token
        ||busy.test_and_set(std::memory_order_acquire))return;
    Guard guard;Memory memory;Record record{};
    if(!current(memory,image_base,record)||record.system!=system
        ||!std::isfinite(delta1)||!std::isfinite(delta2)||token!=active())return;
    if(sampled_tick_serial.exchange(token,std::memory_order_acq_rel)==token)return;
    record.serial=token;record.tick=GetTickCount64();record.thread=GetCurrentThreadId();
    record.caller=reinterpret_cast<Address>(__builtin_return_address(0));record.delta1=delta1;record.delta2=delta2;
    publish(record);
}
__attribute__((noinline)) Address observe_end(Address callback,Address b,Address c,Address d) {
    const auto next=original_end.load(std::memory_order_acquire);const auto token=active();
    if(!token||busy.test_and_set(std::memory_order_acquire))return next(callback,b,c,d);
    Guard guard;Memory memory;Record record{};
    if(!stage(memory,image_base,callback,record)||token!=active())return next(callback,b,c,d);
    record.serial=token;record.tick=GetTickCount64();record.thread=GetCurrentThreadId();record.end=true;
    record.caller=reinterpret_cast<Address>(__builtin_return_address(0));
    const auto result=next(callback,b,c,d);
    after(memory,image_base,record);publish(record);return result;
}
bool code(Address rva,const char* expected) {
    std::uint8_t actual[32]{},bytes[32]{};
    if(std::strlen(expected)!=64)return false;
    for(unsigned i=0;i<32;++i){unsigned n{};if(std::sscanf(expected+i*2,"%2x",&n)!=1)return false;bytes[i]=std::uint8_t(n);}
    Memory m;return m.read(image_base+rva,actual,32)&&std::memcmp(actual,bytes,32)==0;
}
DWORD WINAPI worker(void* module) {
    wchar_t path[32768]{},exe[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),path,32768)||!GetModuleFileNameW(nullptr,exe,32768))return 1;
    std::wstring folder(path);folder.resize(folder.find_last_of(L"\\/")+1);
    if(folder.rfind(L"E:\\RED MOD\\",0)!=0||folder.find(L"..")!=std::wstring::npos)return 2;
    auto config=folder+L"SequenceLifecycle.ini";
    log_file=CreateFileW((folder+L"SequenceLifecycle.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(log_file==INVALID_HANDLE_VALUE)return 3;event("loaded_no_hook_yet");
    if(GetPrivateProfileIntW(L"Observer",L"Enabled",0,config.c_str())!=1){event("disabled");return 4;}
    image_base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));
    std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
        ||!code(0x33fa6b0,"40535741574883ec40488b99d0000000488bf9c5f829742430c5f8297c242048")
        ||!code(0x8ec8b20,"48895c2410488974241855574156488d6c24b94881eca00000004889cf31f648")){
        event("unsupported_host_or_code");return 5;
    }
    auto tick=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x33fa6b0),&observe_tick,safetyhook::InlineHook::StartDisabled);
    auto end=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x8ec8b20),&observe_end,safetyhook::InlineHook::StartDisabled);
    if(!tick||!end){event("hook_create_failed");return 6;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){event("pin_failed");return 7;}
    tick_hook=new safetyhook::InlineHook(std::move(*tick));end_hook=new safetyhook::InlineHook(std::move(*end));
    original_tick.store(tick_hook->original<Tick>(),std::memory_order_release);
    original_end.store(end_hook->original<End>(),std::memory_order_release);
    if(!tick_hook->enable()){event("tick_enable_failed");return 8;}
    if(!end_hook->enable()){event("end_enable_failed_tick_passthrough");return 9;}
    event("ready_passthrough");
    auto seen=GetPrivateProfileIntW(L"Observer",L"RequestSerial",0,config.c_str());
    for(;;){Sleep(50);flush();
        auto armed=serial.load(std::memory_order_acquire);
        if(armed&&!active()){serial.store(0,std::memory_order_release);event("expired",armed);}
        auto newer=GetPrivateProfileIntW(L"Observer",L"RequestSerial",seen,config.c_str());
        if(newer==seen)continue;seen=newer;serial.store(0,std::memory_order_release);
        if(!seen||GetPrivateProfileIntW(L"Observer",L"Capture",0,config.c_str())!=1){event("cancelled",seen);continue;}
        expiry.store(GetTickCount64()+120000,std::memory_order_release);serial.store(seen,std::memory_order_release);event("armed",seen);
    }
}
} // namespace
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID) {
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,module,0,nullptr);if(t)CloseHandle(t);}return TRUE;
}
