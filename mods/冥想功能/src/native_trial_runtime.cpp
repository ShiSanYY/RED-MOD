// Experimental, explicitly loaded DLL. Does not install itself or write to the
// game's directory. NOT the complete meditation mod or the feedback bridge.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <bcrypt.h>
#include <atomic>
#include <cstdio>
#include <string>
#include <vector>
#include "safetyhook.hpp"
#include "native_clip_resolver.hpp"

namespace {
using namespace meditation::native;
using Submit = std::uint32_t(*)(void*, const Request98*);
std::atomic<Submit> original{};
std::atomic<std::uint64_t> command{}, expiry{};
std::atomic_flag busy = ATOMIC_FLAG_INIT;
RequestApi api;
Address image_base = 0;
HANDLE log_file = INVALID_HANDLE_VALUE;
// Intentionally process-lifetime: the DLL is pinned before enabling. There is
// no unsafe timed FreeLibrary/hot reload while callers can use the trampoline.
safetyhook::InlineHook* permanent_hook = nullptr;
struct SelfMemory {
    std::size_t bytes = 0;
    bool read(Address p, void* out, std::size_t n) {
        if (p < 0x10000 || p > 0x0000800000000000ULL - n || n > 512 || bytes+n > 65536) return false;
        SIZE_T done=0; bytes += n;
        return ReadProcessMemory(GetCurrentProcess(), reinterpret_cast<void*>(p), out, n, &done) && done==n;
    }
};
void log(const char* event, std::uint64_t a=0, std::uint64_t b=0, std::uint64_t c=0) {
    if (log_file == INVALID_HANDLE_VALUE) return;
    char line[240];
    const auto n = std::snprintf(line,sizeof(line),"tick=%llu %s a=%llu b=%llu c=%llu\r\n",
        static_cast<unsigned long long>(GetTickCount64()),event,
        static_cast<unsigned long long>(a),static_cast<unsigned long long>(b),static_cast<unsigned long long>(c));
    DWORD written=0; if(n>0 && std::size_t(n)<sizeof(line)) WriteFile(log_file,line,DWORD(n),&written,nullptr);
}
bool foreground() {
    DWORD pid=0; GetWindowThreadProcessId(GetForegroundWindow(),&pid); return pid==GetCurrentProcessId();
}
bool direction_held() {
    constexpr int keys[] = {'W','A','S','D',VK_UP,VK_LEFT,VK_DOWN,VK_RIGHT};
    for (int key : keys)
        if (GetAsyncKeyState(key)&0x8000) return true;
    return false;
}
void cancel(std::uint64_t expected, const char* why) {
    if(command.compare_exchange_strong(expected,0,std::memory_order_acq_rel)) log(why,expected>>32);
}
struct BusyScope { ~BusyScope() { busy.clear(std::memory_order_release); } };
// Hold the resolver-selected native reference while copying the clip binding.
// This is a collection or a receiver-owned clip, not the raw sequence stage.
// This is not a solution for calling on an arbitrary external/worker thread.
struct NativeReferenceLease {
    void* ref = nullptr;
    explicit NativeReferenceLease(Address p) { void* from=reinterpret_cast<void*>(p); api.assign_reference(&ref,&from); }
    ~NativeReferenceLease() { api.release_reference(&ref); }
};

__attribute__((noinline)) std::uint32_t replacement(void* owner, const Request98* request) {
    auto next = original.load(std::memory_order_acquire);
    const auto token = command.load(std::memory_order_acquire);
    const auto caller = reinterpret_cast<Address>(__builtin_return_address(0));
    if (!token || caller != image_base + 0x9dc23e || !request || busy.test_and_set(std::memory_order_acquire))
        return next(owner,request);
    BusyScope scope;
    if (GetTickCount64() >= expiry.load(std::memory_order_acquire) || !foreground()) {
        cancel(token,"cancelled_expired_or_focus"); return next(owner,request);
    }
    // Only the callback holding busy accesses this session state. Limit each
    // channel to one replacement and never reuse actor addresses across trials.
    static std::uint64_t session=0;
    static unsigned channels=0, attempts=0;
    static Address actor=0, world=0;
    if(session!=token) { session=token; channels=attempts=0; actor=world=0; }
    if(++attempts>256) { cancel(token,"cancelled_attempt_limit"); return next(owner,request); }
    if(request->channel<0 || request->channel>1 || (channels&(1u<<request->channel)) || direction_held())
        return next(owner,request);
    // No native function is called on rejected candidates.
    if(request->reference70 || request->reference80 || !request->clip.name_space || !request->clip.resource)
        return next(owner,request);
    for(auto flag:request->flags40) if(flag) return next(owner,request);
    SelfMemory memory;
    ClipResolver<SelfMemory>::Result resolved{};
    try {
        resolved = ClipResolver(memory,image_base).resolve(reinterpret_cast<Address>(owner),*request,
            TrialClip(std::uint32_t(token)));
    } catch(const ResolveFailure&) {
        if(attempts==1) log("candidate_not_eligible",token>>32);
        return next(owner,request);
    }
    if((actor && (actor!=resolved.actor || world!=resolved.world))) {
        cancel(token,"cancelled_player_changed"); return next(owner,request);
    }
    actor=resolved.actor; world=resolved.world;
    if(command.load(std::memory_order_acquire)!=token || GetTickCount64()>=expiry.load(std::memory_order_acquire))
        return next(owner,request);
    NativeReferenceLease lease(resolved.keep_alive_reference);
    // From here, no catch-and-retry: if the native call fails, invoking it a
    // second time could duplicate work. SEH/crash recovery is NOT claimed.
    channels |= 1u << request->channel;
    log("submit_replacement",token>>32,std::uint32_t(request->channel),resolved.clip.name_key);
    const auto result = submit_clip_trial(api,true,*request,resolved.clip,
        [&](const Request98& copied) { return next(owner,&copied); });
    log(result.status==TrialStatus::SubmittedReplacement ? "native_request_accepted" : "native_request_rejected",
        token>>32,std::uint32_t(request->channel),result.native_result);
    if(result.status!=TrialStatus::SubmittedReplacement) cancel(token,"cancelled_native_refusal");
    else if(channels==3) cancel(token,"trial_two_channels_submitted");
    return result.native_result;
}

bool code_is(Address rva, const char* hex) {
    std::uint8_t expected[64]{}, actual[64]{}; std::size_t n=0;
    for(; hex[n*2] && n<sizeof(expected); ++n) {
        unsigned byte=0; if(std::sscanf(hex+n*2,"%2x",&byte)!=1) return false; expected[n]=std::uint8_t(byte);
    }
    SelfMemory memory;
    return memory.read(image_base+rva,actual,n) && std::memcmp(actual,expected,n)==0;
}
bool supported_code() {
    SelfMemory memory; IMAGE_DOS_HEADER dos{}; IMAGE_NT_HEADERS64 nt{};
    if(!memory.read(image_base,&dos,sizeof(dos)) || dos.e_magic!=IMAGE_DOS_SIGNATURE || dos.e_lfanew<0) return false;
    if(!memory.read(image_base+dos.e_lfanew,&nt,sizeof(nt)) || nt.Signature!=IMAGE_NT_SIGNATURE) return false;
    if(nt.FileHeader.TimeDateStamp!=0x6a998dc4 || nt.OptionalHeader.SizeOfImage!=0x16f1f000
        || nt.FileHeader.Machine!=IMAGE_FILE_MACHINE_AMD64) return false;
    return code_is(0x2cc6f10,"48895c2408574883ec30488b8100020000488bfa488bd94885c0740680781501")
        && code_is(0x9dc239,"e8d2ac2e02c5f857c0c5f82ff07675488b8388000000488b4808488b4168488b")
        && code_is(0x3f7560,"48895c2408488974241048897c241841564883ec200fb602488bf28801488bf9")
        && code_is(0x40be00,"48895c2410574883ec20488b39488bd9488b0a488d15a6e6510648890b483bca")
        && code_is(0x404780,"48895c2408574883ec20488bfa488bd9483bd17464488b09483b0a745c4885c9")
        && code_is(0x384a00,"4883ec28488bc1488b094885c9744648c700000000008079140048895c242074")
        && code_is(0x38e940,"48895c24104889742418574883ec20488b19488d3567bb5906488bf9483bde74")
        && code_is(0x9d7cf0,"48895c240848896c24184889742420");
}
bool supported_file(const wchar_t* path) {
    // Whole executable hash + live code checks; never a generic pattern guess.
    BCRYPT_ALG_HANDLE alg=nullptr; BCRYPT_HASH_HANDLE hash=nullptr;
    if(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)<0) return false;
    DWORD size=0,done=0;
    bool ok=BCryptGetProperty(alg,BCRYPT_OBJECT_LENGTH,reinterpret_cast<PUCHAR>(&size),sizeof(size),&done,0)>=0;
    std::vector<UCHAR> object(size);
    ok=ok && BCryptCreateHash(alg,&hash,object.data(),size,nullptr,0,0)>=0;
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
    ok=ok && file!=INVALID_HANDLE_VALUE;
    std::vector<UCHAR> buffer(1<<20);
    while(ok) {
        if(!ReadFile(file,buffer.data(),DWORD(buffer.size()),&done,nullptr)) { ok=false; break; }
        if(!done) break;
        ok=BCryptHashData(hash,buffer.data(),done,0)>=0;
    }
    UCHAR digest[32]{};
    ok=ok && BCryptFinishHash(hash,digest,sizeof(digest),0)>=0;
    constexpr UCHAR expected[]={0x4d,0x99,0xc1,0x5c,0x58,0xbd,0x20,0xa9,0x4d,0x35,0x4d,0x10,0xae,0x39,0x5d,0x1f,0xac,0x77,0x7d,0x59,0xef,0x52,0xcb,0xa8,0x08,0x0d,0xc3,0xfc,0x8d,0xc6,0xf4,0x54};
    ok=ok && std::memcmp(digest,expected,32)==0;
    if(file!=INVALID_HANDLE_VALUE) CloseHandle(file);
    if(hash) BCryptDestroyHash(hash); BCryptCloseAlgorithmProvider(alg,0); return ok;
}
DWORD WINAPI worker(void* module) {
    wchar_t module_path[32768]{}, exe_path[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),module_path,32768) || !GetModuleFileNameW(nullptr,exe_path,32768)) return 1;
    // Trial outputs are confined to the explicit project, regardless of CWD.
    std::wstring folder(module_path); folder.resize(folder.find_last_of(L"\\/")+1);
    if(folder.rfind(L"E:\\RED MOD\\",0)!=0 || folder.find(L"..")!=std::wstring::npos) return 2;
    const auto config=folder+L"NativeClipTrial.ini";
    log_file=CreateFileW((folder+L"NativeClipTrial.log").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(log_file==INVALID_HANDLE_VALUE) return 3;
    log("loaded_no_hook_yet");
    if(GetPrivateProfileIntW(L"Trial",L"Enabled",0,config.c_str())!=1) { log("disabled"); return 4; }
    const auto basename=std::wstring_view(exe_path).substr(std::wstring_view(exe_path).find_last_of(L"\\/")+1);
    image_base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));
    if(basename!=L"CrimsonDesert.exe" || !supported_file(exe_path) || !supported_code()) { log("unsupported_host_or_code"); return 5; }
    api={reinterpret_cast<void*>(image_base+0x692a4c0),
        reinterpret_cast<decltype(api.copy)>(image_base+0x3f7560),
        reinterpret_cast<decltype(api.assign_name)>(image_base+0x40be00),
        reinterpret_cast<decltype(api.assign_reference)>(image_base+0x404780),
        reinterpret_cast<decltype(api.release_reference)>(image_base+0x384a00),
        reinterpret_cast<decltype(api.release_name)>(image_base+0x38e940)};
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x2cc6f10),
        reinterpret_cast<void*>(&replacement),safetyhook::InlineHook::StartDisabled);
    if(!made) { log("hook_create_failed"); return 6; }
    HMODULE pinned=nullptr;
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,
        reinterpret_cast<LPCWSTR>(&worker),&pinned)) { log("module_pin_failed"); return 7; }
    permanent_hook=new safetyhook::InlineHook(std::move(*made));
    original.store(permanent_hook->original<Submit>(),std::memory_order_release);
    if(!permanent_hook->enable()) { log("hook_enable_failed"); return 8; }
    log("ready_passthrough");
    auto serial=GetPrivateProfileIntW(L"Trial",L"RequestSerial",0,config.c_str());
    for(;;) {
        Sleep(100);
        const auto token=command.load(std::memory_order_acquire);
        if(token && (GetTickCount64()>=expiry.load(std::memory_order_acquire) || !foreground())) cancel(token,"cancelled_expired_or_focus");
        const auto newer=GetPrivateProfileIntW(L"Trial",L"RequestSerial",serial,config.c_str());
        if(newer==serial) continue;
        serial=newer;
        const auto choice=GetPrivateProfileIntW(L"Trial",L"Clip",0,config.c_str());
        command.store(0,std::memory_order_release);
        if(!valid_trial_choice(choice) || !serial) { log("cancel_command",serial); continue; }
        // Ten seconds allows the user to return to the game after writing INI.
        // Arm waits for focus below; the deadline never extends automatically.
        const auto until=GetTickCount64()+10000;
        while(!foreground() && GetTickCount64()<until
            && GetPrivateProfileIntW(L"Trial",L"RequestSerial",serial,config.c_str())==serial) Sleep(100);
        if(GetPrivateProfileIntW(L"Trial",L"RequestSerial",serial,config.c_str())!=serial) { log("superseded_before_arm",serial); continue; }
        if(!foreground()) { log("no_focus_before_deadline",serial); continue; }
        expiry.store(until,std::memory_order_release);
        command.store((std::uint64_t(serial)<<32)|choice,std::memory_order_release);
        log("armed",serial,choice);
    }
}
} // namespace

BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID) {
    if(reason==DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(module);
        HANDLE thread=CreateThread(nullptr,0,worker,module,0,nullptr);
        if(thread) CloseHandle(thread);
    }
    return TRUE;
}
