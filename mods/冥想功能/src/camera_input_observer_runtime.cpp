// Passive camera input diagnosis; calls original once and never changes inputs.
#include "observer_host.hpp"
#include "repeatable_runtime.hpp"
#include "safetyhook.hpp"
#include <cstdio>
#include <string>
namespace {
using Address=std::uintptr_t;
using Function=Address(*)(Address,Address,Address);
using meditation::observer_host::Memory;
struct Record {std::uint64_t token{},tick{};Address script{},caller{};DWORD thread{};std::uint8_t blocked{};std::array<float,6> values{};bool before_ok{},after_ok{};};
meditation::repeatable::Records<128,Record> records;
std::atomic<Function> original_input{};
std::atomic<std::uint64_t> serial{},expiry{},next_sample{};
Address image_base{};HANDLE log_file=INVALID_HANDLE_VALUE;safetyhook::InlineHook* input_hook{};
std::uint64_t active(){const auto token=serial.load(std::memory_order_acquire);return token&&GetTickCount64()<expiry.load(std::memory_order_acquire)?token:0;}
void emit(const std::string& line){if(log_file!=INVALID_HANDLE_VALUE){DWORD done{};WriteFile(log_file,line.data(),DWORD(line.size()),&done,nullptr);}}
void event(const char* name,std::uint64_t token=0){char line[240];std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"pid\":%lu,\"tick\":%llu,\"serial\":%llu}\n",name,static_cast<unsigned long>(GetCurrentProcessId()),static_cast<unsigned long long>(GetTickCount64()),static_cast<unsigned long long>(token));emit(line);}
void flush(){for(unsigned i=0;i<128;++i)if(auto r=records.ready(i)){
    char line[700];std::snprintf(line,sizeof(line),"{\"event\":\"input\",\"serial\":%llu,\"tick\":%llu,\"script\":\"0x%llx\",\"caller\":\"0x%llx\",\"thread\":%lu,\"blocked\":%u,\"before_ok\":%u,\"after_ok\":%u,\"values\":[%.9g,%.9g,%.9g,%.9g,%.9g,%.9g]}\n",
        (unsigned long long)r->token,(unsigned long long)r->tick,(unsigned long long)r->script,(unsigned long long)r->caller,(unsigned long)r->thread,unsigned(r->blocked),unsigned(r->before_ok),unsigned(r->after_ok),double(r->values[0]),double(r->values[1]),double(r->values[2]),double(r->values[3]),double(r->values[4]),double(r->values[5]));emit(line);records.consumed(i);
}}
__attribute__((noinline)) Address input(Address script,Address output,Address frame){
    const auto error=GetLastError();const auto next=original_input.load(std::memory_order_acquire);const auto token=active();const auto now=GetTickCount64();
    auto expected=next_sample.load();
    if(!token||now<expected||!next_sample.compare_exchange_strong(expected,now+50)){SetLastError(error);return next(script,output,frame);}
    auto index=records.reserve();if(index==decltype(records)::unavailable){SetLastError(error);return next(script,output,frame);}
    auto& r=records.writable(index);r={};r.token=token;r.tick=now;r.script=script;r.thread=GetCurrentThreadId();r.caller=Address(__builtin_return_address(0))-image_base;
    Memory m;r.before_ok=m.read(script+0x1e4,&r.blocked,1);SetLastError(error);
    const auto result=next(script,output,frame);const auto after_error=GetLastError();
    Memory after;r.after_ok=result==output&&after.read(output,r.values.data(),sizeof(r.values));records.publish(index);SetLastError(after_error);return result;
}
bool code(Address rva,const char* expected){
    std::uint8_t bytes[32]{},actual[32]{};
    if(std::strlen(expected)!=64)return false;
    for(unsigned i=0;i<32;++i){unsigned v{};if(std::sscanf(expected+i*2,"%2x",&v)!=1)return false;bytes[i]=std::uint8_t(v);}
    Memory memory;return memory.read(image_base+rva,actual,32)&&std::memcmp(actual,bytes,32)==0;
}
[[maybe_unused]] DWORD WINAPI worker(void* module){
    wchar_t path[32768]{},exe[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),path,32768)||!GetModuleFileNameW(nullptr,exe,32768))return 1;
    std::wstring folder(path);folder.resize(folder.find_last_of(L"\\/")+1);
    if(folder!=L"E:\\RED MOD\\mods\\\u51a5\u60f3\u529f\u80fd\\build\\camera-input-observer\\")return 2;
    const auto config=folder+L"CameraInputObserver.ini";
    log_file=CreateFileW((folder+L"CameraInputObserver.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(log_file==INVALID_HANDLE_VALUE)return 3;event("loaded_no_hook_yet");
    if(GetPrivateProfileIntW(L"Observer",L"Enabled",0,config.c_str())!=1){event("disabled");return 4;}
    image_base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
        ||!code(0x1126730,"4c8944241855535641564157488d6c24c94881eca000000080b9e4010000004d")){event("unsupported_host_or_code");return 5;}
    auto one=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x1126730),&input,safetyhook::InlineHook::StartDisabled);
    if(!one){event("hook_create_failed");return 6;}HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){event("pin_failed");return 7;}
    input_hook=new safetyhook::InlineHook(std::move(*one));original_input.store(input_hook->original<Function>(),std::memory_order_release);
    if(!input_hook->enable()){event("enable_failed");return 8;}
    event("ready_passthrough");auto seen=GetPrivateProfileIntW(L"Observer",L"RequestSerial",0,config.c_str());
    for(;;){Sleep(50);flush();const auto armed=serial.load(std::memory_order_acquire);
        if(armed&&!active()){serial.store(0,std::memory_order_release);event("expired",armed);}
        const auto newer=GetPrivateProfileIntW(L"Observer",L"RequestSerial",seen,config.c_str());if(newer==seen)continue;seen=newer;serial.store(0,std::memory_order_release);
        if(!seen||GetPrivateProfileIntW(L"Observer",L"Capture",0,config.c_str())!=1){event("cancelled",seen);continue;}
        expiry.store(GetTickCount64()+120000,std::memory_order_release);serial.store(seen,std::memory_order_release);event("armed",seen);
    }
}
} // namespace
#ifndef CAMERA_OBSERVER_FIXTURE
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,module,0,nullptr);if(t)CloseHandle(t);}return TRUE;}
#endif
