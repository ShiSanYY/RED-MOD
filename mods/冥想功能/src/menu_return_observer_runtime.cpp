// Bounded passive observation of menu selection and its native UI request.
// No menu suppression, animation command, game object write, or added UI call.
#include "observer_host.hpp"
#include "sequence_observer.hpp"
#include "safetyhook.hpp"
#include <cstdio>
#include <string>

namespace {
using Address=std::uintptr_t;
using Function=Address (*)(Address,Address,Address,Address);
using meditation::observer_host::Memory;
constexpr unsigned capacity=64;
struct MenuRecord {
    std::uint64_t serial{},before{},after{};
    DWORD thread{};
    unsigned site{},frame_count{};
    Address caller{},a{},b{},c{},d{},result{};
    std::array<Address,24> stack{};
    std::array<unsigned char,64> panel{},subpanel{};
    bool panel_read{},subpanel_read{};
};
meditation::sequence_observer::Records<capacity,MenuRecord> records;
std::atomic<Function> original_menu{},original_dispatch{};
std::atomic<std::uint64_t> serial{},expiry{};
Address image_base{};
HANDLE log_file=INVALID_HANDLE_VALUE;
safetyhook::InlineHook *menu_hook{},*dispatch_hook{};

template<class Reader> bool read_name(Reader& memory,Address address,std::array<unsigned char,64>& out){
    out.fill(0);
    if(!address)return true;
    // Read only through the terminator, so a valid short string at a page end
    // does not require an unrelated adjacent page to be readable.
    for(unsigned i=0;i<out.size();++i){
        if(!memory.read(address+i,&out[i],1))return false;
        if(!out[i])return true;
    }
    return false;
}
std::uint64_t active(){const auto token=serial.load(std::memory_order_acquire);return token&&GetTickCount64()<expiry.load(std::memory_order_acquire)?token:0;}
void emit(const std::string& line){if(log_file!=INVALID_HANDLE_VALUE){DWORD done{};WriteFile(log_file,line.data(),DWORD(line.size()),&done,nullptr);}}
void event(const char* name,std::uint64_t token=0){char line[240];std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"pid\":%lu,\"tick\":%llu,\"serial\":%llu}\n",name,static_cast<unsigned long>(GetCurrentProcessId()),static_cast<unsigned long long>(GetTickCount64()),static_cast<unsigned long long>(token));emit(line);}
std::string hex_name(const std::array<unsigned char,64>& value){static constexpr char digits[]="0123456789abcdef";std::string out;for(auto v:value){out+=digits[v>>4];out+=digits[v&15];}return out;}
void flush(){for(unsigned i=0;i<capacity;++i)if(auto r=records.ready(i)){
    char first[1200];std::snprintf(first,sizeof(first),"{\"event\":\"menu_call_observed\",\"pid\":%lu,\"serial\":%llu,\"before\":%llu,\"after\":%llu,\"thread\":%lu,\"site\":\"0x%x\",\"caller\":\"0x%llx\",\"caller_rva\":\"0x%llx\",\"a\":\"0x%llx\",\"b\":\"0x%llx\",\"c\":\"0x%llx\",\"d\":\"0x%llx\",\"result\":\"0x%llx\",\"panel_read\":%s,\"subpanel_read\":%s,\"panel_hex\":\"%s\",\"subpanel_hex\":\"%s\",\"stack\":[",
        static_cast<unsigned long>(GetCurrentProcessId()),static_cast<unsigned long long>(r->serial),static_cast<unsigned long long>(r->before),static_cast<unsigned long long>(r->after),static_cast<unsigned long>(r->thread),r->site,
        static_cast<unsigned long long>(r->caller),static_cast<unsigned long long>(r->caller>=image_base&&r->caller<image_base+0x16f1f000?r->caller-image_base:0),
        static_cast<unsigned long long>(r->a),static_cast<unsigned long long>(r->b),static_cast<unsigned long long>(r->c),static_cast<unsigned long long>(r->d),static_cast<unsigned long long>(r->result),
        r->panel_read?"true":"false",r->subpanel_read?"true":"false",hex_name(r->panel).c_str(),hex_name(r->subpanel).c_str());
    std::string line(first);
    for(unsigned j=0;j<r->frame_count;++j){char frame[100];const auto at=r->stack[j];std::snprintf(frame,sizeof(frame),"%s{\"address\":\"0x%llx\",\"game_rva\":\"0x%llx\"}",j?",":"",static_cast<unsigned long long>(at),static_cast<unsigned long long>(at>=image_base&&at<image_base+0x16f1f000?at-image_base:0));line+=frame;}
    line+="]}\n";emit(line);records.consumed(i);
}}
Address forward_observed(Function next,unsigned site,Address caller,Address a,Address b,Address c,Address d){
    const auto saved_error=GetLastError();const auto token=active();
    const auto index=token?records.reserve():decltype(records)::unavailable;
    if(index==decltype(records)::unavailable){SetLastError(saved_error);return next(a,b,c,d);}
    auto& record=records.writable(index);record.serial=token;record.site=site;record.caller=caller;
    record.before=GetTickCount64();record.thread=GetCurrentThreadId();record.a=a;record.b=b;record.c=c;record.d=d;
    Memory memory;record.panel_read=read_name(memory,b,record.panel);record.subpanel_read=read_name(memory,c,record.subpanel);
    void* frames[24]{};record.frame_count=CaptureStackBackTrace(0,24,frames,nullptr);
    for(unsigned i=0;i<record.frame_count;++i)record.stack[i]=reinterpret_cast<Address>(frames[i]);
    SetLastError(saved_error);
    const auto result=next(a,b,c,d);const auto result_error=GetLastError();
    record.result=result;record.after=GetTickCount64();records.publish(index);
    SetLastError(result_error);return result;
}
__attribute__((noinline)) Address menu(Address a,Address b,Address c,Address d){return forward_observed(original_menu.load(std::memory_order_acquire),0xcf5360,reinterpret_cast<Address>(__builtin_return_address(0)),a,b,c,d);}
__attribute__((noinline)) Address dispatch(Address a,Address b,Address c,Address d){return forward_observed(original_dispatch.load(std::memory_order_acquire),0x5cd530,reinterpret_cast<Address>(__builtin_return_address(0)),a,b,c,d);}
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
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\menu-return-observer\\")return 2;
    const auto config=folder+L"MenuReturnObserver.ini";
    log_file=CreateFileW((folder+L"MenuReturnObserver.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(log_file==INVALID_HANDLE_VALUE)return 3;event("loaded_no_hook_yet");
    if(GetPrivateProfileIntW(L"Observer",L"Enabled",0,config.c_str())!=1){event("disabled");return 4;}
    image_base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
        ||!code(0xcf5360,"48895c2408488954241055565741544155415641574883ec504d8be0488bea4c")
        ||!code(0x5cd530,"48895c241048896c2418488974242048894c24085741544155415641574883ec")){event("unsupported_host_or_code");return 5;}
    auto one=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0xcf5360),&menu,safetyhook::InlineHook::StartDisabled);
    auto two=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x5cd530),&dispatch,safetyhook::InlineHook::StartDisabled);
    if(!one||!two){event("hook_create_failed");return 6;}HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){event("pin_failed");return 7;}
    menu_hook=new safetyhook::InlineHook(std::move(*one));dispatch_hook=new safetyhook::InlineHook(std::move(*two));
    original_menu.store(menu_hook->original<Function>(),std::memory_order_release);original_dispatch.store(dispatch_hook->original<Function>(),std::memory_order_release);
    if(!menu_hook->enable()||!dispatch_hook->enable()){event("enable_failed");return 8;}
    event("ready_passthrough");auto seen=GetPrivateProfileIntW(L"Observer",L"RequestSerial",0,config.c_str());
    for(;;){Sleep(50);flush();const auto armed=serial.load(std::memory_order_acquire);
        if(armed&&!active()){serial.store(0,std::memory_order_release);event("expired",armed);}
        const auto newer=GetPrivateProfileIntW(L"Observer",L"RequestSerial",seen,config.c_str());if(newer==seen)continue;seen=newer;serial.store(0,std::memory_order_release);
        if(!seen||GetPrivateProfileIntW(L"Observer",L"Capture",0,config.c_str())!=1){event("cancelled",seen);continue;}
        expiry.store(GetTickCount64()+120000,std::memory_order_release);serial.store(seen,std::memory_order_release);event("armed",seen);
    }
}
} // namespace
#ifndef MENU_OBSERVER_FIXTURE
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,module,0,nullptr);if(t)CloseHandle(t);}return TRUE;}
#endif
