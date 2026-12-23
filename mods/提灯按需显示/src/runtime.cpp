#include "vendor/observer_host.hpp"
#include "vendor/prepare_hook.hpp"
#include "lantern_memory.hpp"
#include <atomic>
#include <cstdio>
#include <string>
namespace {
using lantern::Address;
Address image_base{};
std::atomic<unsigned> status{},last_pose{},failed{};
std::atomic<unsigned long long> hidden_frames{},raised_frames{},unavailable_frames{};
std::atomic<DWORD> update_thread{};
std::atomic<bool> ready{};
thread_local bool in_frame{};
safetyhook::MidHook *before_hook{},*after_hook{};
survival::PreparationStatus preparation;
std::array<lantern::Lease<lantern::Model>,3> leases{};
struct Memory {
    unsigned used{};
    bool read(Address at,void* out,std::size_t n) {
        if(at<0x10000||!n||n>512||at>0x800000000000ULL-n||used+n>16384)return false;
        used+=unsigned(n);SIZE_T done{};
        return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(at),out,n,&done)&&done==n;
    }
};
struct Api {
    bool owns(const lantern::Model& model){Memory m;return lantern::identity(m,image_base,model);}
    bool value(const lantern::Model& model,float& alpha) {
        Memory m;return owns(model)&&m.read(model.component+0xf4,&alpha,4)&&std::isfinite(alpha)&&alpha>=0.f&&alpha<=1.f;
    }
    bool opacity(const lantern::Model& model,float alpha) {
        float now{};if(!std::isfinite(alpha)||alpha<0||alpha>1||!value(model,now))return false;
        if(now==alpha)return true;
        // Same native material setter as accepted meditation EquipmentApi.
        // Deliberately no component-enable, transform, scene, or FX calls.
        using Set=void(*)(Address,const float*);
        reinterpret_cast<Set>(image_base+0x2cbb2d0)(model.component,&alpha);
        return value(model,now)&&now==alpha;
    }
};
bool code(Address rva,const char* hex) {
    const auto n=std::strlen(hex)/2;if(!n||n>128)return false;
    std::array<unsigned char,128> expected{},actual{};
    for(unsigned i=0;i<n;++i){unsigned v{};if(std::sscanf(hex+i*2,"%2x",&v)!=1)return false;expected[i]=static_cast<unsigned char>(v);}
    Memory m;return m.read(image_base+rva,actual.data(),n)&&!std::memcmp(actual.data(),expected.data(),n);
}
void before(safetyhook::Context&) {
    if(!ready.load(std::memory_order_acquire))return;
    DWORD expected=0;const auto tid=GetCurrentThreadId();
    update_thread.compare_exchange_strong(expected,tid);
    if(update_thread.load()!=tid||in_frame){failed.store(1);return;}
    in_frame=true;
    // Undo our material override before original game and meditation can capture it.
    Api api;for(auto& lease:leases)if(!lease.restore(api))failed.store(1);
}
void after(safetyhook::Context&) {
    if(!ready.load(std::memory_order_acquire)||update_thread.load()!=GetCurrentThreadId()||!in_frame)return;
    in_frame=false;if(failed.load())return;
    Memory m;lantern::Snapshot s{};
    if(!lantern::read(m,image_base,s)){++unavailable_frames;last_pose=0;return;}
    const auto p=lantern::pose(s.models[0].socket.data(),s.models[0].pivot.data());
    last_pose=unsigned(p);
    if(p==lantern::Pose::raised){++raised_frames;return;}
    if(p==lantern::Pose::unknown){++unavailable_frames;return;}
    Api api;
    for(unsigned i=0;i<s.models.size();++i) {
        const auto& model=s.models[i];
        if(!model.record||!model.enabled||model.opacity==0.f)continue;
        if(!leases[i].hide(api,model)) {
            failed=1;for(auto& lease:leases)lease.restore(api);return;
        }
    }
    ++hidden_frames;
}
DWORD WINAPI worker(void*) {
    status=1;wchar_t exe[32768]{};
    if(!GetModuleFileNameW(nullptr,exe,32768)){status=4;return 1;}
    image_base=Address(GetModuleHandleW(nullptr));std::wstring filename(exe);
    filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
       ||!code(0xa55e9a,"498b5760498b4718488b4868c5fa105268c5fa104a64488b8900100000e8b4699a02")
       ||!code(0xa55edc,"0f84b5000000")
       ||!code(0x2cbb2d0,"48895c24084889742410574883ec30488bf9488db1f4000000c5fa1002c5f82e")) {
        status=2;return 2;
    }
    constexpr unsigned char pre[]={0x49,0x8b,0x57,0x60,0x49,0x8b,0x47,0x18};
    constexpr unsigned char post[]={0x0f,0x84,0xb5,0x00,0x00,0x00};
    auto a=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(image_base+0xa55e9a),pre,8,
      [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+0xa55e9a),before,safetyhook::MidHook::StartDisabled);},preparation,1);
    if(!a){status=4;return 3;}
    auto b=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(image_base+0xa55edc),post,6,
      [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+0xa55edc),after,safetyhook::MidHook::StartDisabled);},preparation,2);
    if(!b){status=4;return 4;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){status=4;return 5;}
    before_hook=new safetyhook::MidHook(std::move(*a));after_hook=new safetyhook::MidHook(std::move(*b));
    // Both sites must be active before any override. The original CALL and its
    // return address a55ebc are untouched, preserving meditation's caller guard.
    // edc is also beyond idle-actions' complete startup byte-check window,
    // allowing either ASI initialization order without blocking that mod.
    if(!before_hook->enable()||!after_hook->enable()){status=4;return 6;}
    ready.store(true,std::memory_order_release);status=3;return 0;
}
}
extern "C" __declspec(dllexport) unsigned LanternVisibilityStatus(){return status.load();}
extern "C" __declspec(dllexport) unsigned LanternVisibilityFailed(){return failed.load();}
extern "C" __declspec(dllexport) unsigned LanternVisibilityPose(){return last_pose.load();}
extern "C" __declspec(dllexport) unsigned long long LanternHiddenFrames(){return hidden_frames.load();}
extern "C" __declspec(dllexport) unsigned long long LanternRaisedFrames(){return raised_frames.load();}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID) {
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,nullptr,0,nullptr);if(t)CloseHandle(t);else status=4;}
    return TRUE;
}
