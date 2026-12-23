// Diagnostic observer only. Does not issue an animation or retain game objects.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <bcrypt.h>
#include <cstdio>
#include <string>
#include <string_view>
#include <vector>
#include "safetyhook.hpp"
#include "sequence_observer.hpp"

namespace {
using namespace meditation::sequence_observer;
std::atomic<Submit> original{};
std::atomic<std::uint64_t> serial{}, expiry{};
std::atomic_flag busy=ATOMIC_FLAG_INIT;
Records<8> records;
Address image_base{};
HANDLE log_file=INVALID_HANDLE_VALUE;
safetyhook::InlineHook* permanent_hook=nullptr;
struct Memory {
    std::size_t used{};
    bool read(Address address,void* target,std::size_t size) noexcept {
        if (address<0x10000 || !size || size>512 || address>0x800000000000ULL-size || used+size>4096) return false;
        used+=size; SIZE_T done{};
        return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(address),target,size,&done) && done==size;
    }
};
void emit(const std::string& line) {
    if(log_file==INVALID_HANDLE_VALUE) return;
    DWORD done{}; WriteFile(log_file,line.data(),static_cast<DWORD>(line.size()),&done,nullptr);
}
void event(const char* name,std::uint64_t value=0) {
    char line[200]; std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"tick\":%llu,\"serial\":%llu}\n",name,
        static_cast<unsigned long long>(GetTickCount64()),static_cast<unsigned long long>(value)); emit(line);
}
std::string hex(const std::uint8_t* bytes,std::size_t size) {
    constexpr char digits[]="0123456789abcdef"; std::string out(size*2,'0');
    for(std::size_t i=0;i<size;++i) {out[i*2]=digits[bytes[i]>>4];out[i*2+1]=digits[bytes[i]&15];} return out;
}
void flush_records() {
    for(unsigned i=0;i<8;++i) if(auto r=records.ready(i)) {
        char line[2048];
        std::snprintf(line,sizeof(line),
            "{\"event\":\"native_request_observed\",\"serial\":%llu,\"tick\":%llu,\"thread\":%u,\"caller_rva\":\"0x%llx\","
            "\"manager\":\"0x%llx\",\"actor\":\"0x%llx\",\"output\":\"0x%llx\",\"request\":\"0x%llx\",\"bindings\":\"0x%llx\","
            "\"returned\":\"0x%llx\",\"result_code\":%u,\"after_read\":%s,\"result_read\":%s,\"before\":\"%s\",\"after\":\"%s\","
            "\"bindings_read\":%s,\"binding_count\":%u,\"binding_header\":\"%s\",\"binding_records\":\"%s\"}\n",
            static_cast<unsigned long long>(r->serial),static_cast<unsigned long long>(r->tick),r->thread,
            static_cast<unsigned long long>(r->caller-image_base),static_cast<unsigned long long>(r->manager),
            static_cast<unsigned long long>(r->actor),static_cast<unsigned long long>(r->output),
            static_cast<unsigned long long>(r->request),static_cast<unsigned long long>(r->bindings),
            static_cast<unsigned long long>(r->returned),r->result_code,r->after_read?"true":"false",r->result_read?"true":"false",
            hex(r->before.data(),r->before.size()).c_str(),hex(r->after.data(),r->after.size()).c_str(),
            r->bindings_read?"true":"false",r->binding_count,hex(r->binding_header.data(),r->binding_header.size()).c_str(),
            hex(r->binding_records.data(),r->binding_count*12).c_str());
        emit(line); records.consumed(i);
    }
}
struct Guard { ~Guard(){busy.clear(std::memory_order_release);} };
__attribute__((noinline)) Address observe(Address manager,Address output,Address request,Address bindings) {
    const auto next=original.load(std::memory_order_acquire);
    const auto token=serial.load(std::memory_order_acquire);
    if(!token || GetTickCount64()>=expiry.load(std::memory_order_acquire)
        || busy.test_and_set(std::memory_order_acquire)) return next(manager,output,request,bindings);
    Guard guard; Memory memory; Record snapshot{};
    if(!eligible(memory,image_base,manager,request,snapshot)
        || token!=serial.load(std::memory_order_acquire)) return next(manager,output,request,bindings);
    const auto index=records.reserve();
    if(index==Records<8>::unavailable) {serial.store(0,std::memory_order_release);return next(manager,output,request,bindings);}
    auto& record=records.writable(index); record=snapshot;
    record.serial=token;record.tick=GetTickCount64();record.thread=GetCurrentThreadId();
    record.caller=reinterpret_cast<Address>(__builtin_return_address(0));record.manager=manager;
    record.output=output;record.request=request;record.bindings=bindings;
    read_bindings(memory,bindings,record);
    const auto result=forward(next,memory,record,manager,output,request,bindings);
    records.publish(index); return result;
}
bool code_is(Address rva,const char* expected_hex) {
    std::uint8_t expected[32]{}, actual[32]{}; std::size_t n=std::strlen(expected_hex)/2;
    if(n>sizeof(expected)) return false;
    for(std::size_t i=0;i<n;++i) {unsigned byte{}; if(std::sscanf(expected_hex+i*2,"%2x",&byte)!=1)return false;expected[i]=std::uint8_t(byte);}
    Memory memory;return memory.read(image_base+rva,actual,n)&&std::memcmp(actual,expected,n)==0;
}
bool supported_code() {
    Memory memory;IMAGE_DOS_HEADER dos{};IMAGE_NT_HEADERS64 nt{};
    if(!memory.read(image_base,&dos,sizeof(dos))||dos.e_magic!=IMAGE_DOS_SIGNATURE||dos.e_lfanew<0)return false;
    if(!memory.read(image_base+dos.e_lfanew,&nt,sizeof(nt))||nt.Signature!=IMAGE_NT_SIGNATURE)return false;
    return nt.FileHeader.TimeDateStamp==0x6a998dc4 && nt.OptionalHeader.SizeOfImage==0x16f1f000
        && nt.FileHeader.Machine==IMAGE_FILE_MACHINE_AMD64
        && code_is(0xa20d80,"4c89442418488954241048894c2408555356574154415541564157488dac2438");
}
bool supported_file(const wchar_t* path) {
    BCRYPT_ALG_HANDLE alg=nullptr;BCRYPT_HASH_HANDLE hash=nullptr;
    if(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)<0)return false;
    DWORD size{},done{};bool ok=BCryptGetProperty(alg,BCRYPT_OBJECT_LENGTH,reinterpret_cast<PUCHAR>(&size),sizeof(size),&done,0)>=0;
    std::vector<UCHAR> object(size);ok=ok&&BCryptCreateHash(alg,&hash,object.data(),size,nullptr,0,0)>=0;
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
    ok=ok&&file!=INVALID_HANDLE_VALUE;std::vector<UCHAR> buffer(1<<20);
    while(ok){if(!ReadFile(file,buffer.data(),DWORD(buffer.size()),&done,nullptr)){ok=false;break;}if(!done)break;ok=BCryptHashData(hash,buffer.data(),done,0)>=0;}
    UCHAR digest[32]{};ok=ok&&BCryptFinishHash(hash,digest,sizeof(digest),0)>=0;
    constexpr UCHAR expected[]={0x4d,0x99,0xc1,0x5c,0x58,0xbd,0x20,0xa9,0x4d,0x35,0x4d,0x10,0xae,0x39,0x5d,0x1f,0xac,0x77,0x7d,0x59,0xef,0x52,0xcb,0xa8,0x08,0x0d,0xc3,0xfc,0x8d,0xc6,0xf4,0x54};
    ok=ok&&std::memcmp(digest,expected,32)==0;
    if(file!=INVALID_HANDLE_VALUE)CloseHandle(file);if(hash)BCryptDestroyHash(hash);BCryptCloseAlgorithmProvider(alg,0);return ok;
}
DWORD WINAPI worker(void* module) {
    wchar_t module_path[32768]{},exe_path[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),module_path,32768)||!GetModuleFileNameW(nullptr,exe_path,32768))return 1;
    std::wstring folder(module_path);folder.resize(folder.find_last_of(L"\\/")+1);
    if(folder.rfind(L"E:\\RED MOD\\",0)!=0||folder.find(L"..")!=std::wstring::npos)return 2;
    const auto config=folder+L"SequenceObserver.ini";
    log_file=CreateFileW((folder+L"SequenceObserver.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(log_file==INVALID_HANDLE_VALUE)return 3;event("loaded_no_hook_yet");
    if(GetPrivateProfileIntW(L"Observer",L"Enabled",0,config.c_str())!=1){event("disabled");return 4;}
    const auto basename=std::wstring_view(exe_path).substr(std::wstring_view(exe_path).find_last_of(L"\\/")+1);
    image_base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));
    if(basename!=L"CrimsonDesert.exe"||!supported_file(exe_path)||!supported_code()){event("unsupported_host_or_code");return 5;}
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0xa20d80),reinterpret_cast<void*>(&observe),safetyhook::InlineHook::StartDisabled);
    if(!made){event("hook_create_failed");return 6;}
    HMODULE pinned{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pinned)){event("module_pin_failed");return 7;}
    permanent_hook=new safetyhook::InlineHook(std::move(*made));original.store(permanent_hook->original<Submit>(),std::memory_order_release);
    if(!permanent_hook->enable()){event("hook_enable_failed");return 8;}event("ready_passthrough");
    auto seen=GetPrivateProfileIntW(L"Observer",L"RequestSerial",0,config.c_str());
    for(;;){
        Sleep(50);flush_records();
        const auto active=serial.load(std::memory_order_acquire);
        if(active&&GetTickCount64()>=expiry.load(std::memory_order_acquire)){serial.store(0,std::memory_order_release);event("expired",active);}
        auto newer=GetPrivateProfileIntW(L"Observer",L"RequestSerial",seen,config.c_str());
        if(newer==seen)continue;seen=newer;serial.store(0,std::memory_order_release);
        if(!seen||GetPrivateProfileIntW(L"Observer",L"Capture",0,config.c_str())!=1){event("cancelled",seen);continue;}
        expiry.store(GetTickCount64()+120000,std::memory_order_release);serial.store(seen,std::memory_order_release);event("armed",seen);
    }
}
} // namespace
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID) {
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);HANDLE thread=CreateThread(nullptr,0,worker,module,0,nullptr);if(thread)CloseHandle(thread);}return TRUE;
}
