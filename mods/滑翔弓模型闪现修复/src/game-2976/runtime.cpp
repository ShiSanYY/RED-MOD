#include "vendor/observer_host.hpp"
#include "vendor/prepare_hook.hpp"
#include "bow_memory.hpp"
#include <atomic>
#include <cstdio>
#include <string>
namespace {
using backbow::Address;
Address image_base{};
std::atomic<unsigned> status{},last_pose{},failed{};
std::atomic<unsigned long long> hidden_frames{},raised_frames{},unavailable_frames{};
std::atomic<DWORD> update_thread{};
std::atomic<bool> ready{};
thread_local bool in_frame{};
safetyhook::MidHook *before_hook{},*after_hook{};
survival::PreparationStatus preparation;
std::array<backbow::Lease<backbow::Model>,7> leases{};
struct Memory {
    unsigned used{};
    bool read(Address at,void* out,std::size_t n) {
        if(at<0x10000||!n||n>512||at>0x800000000000ULL-n||used+n>16384)return false;
        used+=unsigned(n);SIZE_T done{};
        return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(at),out,n,&done)&&done==n;
    }
};
struct Api {
    bool owns(const backbow::Model& model){Memory m;return backbow::identity(m,image_base,model);}
    bool value(const backbow::Model& model,float& alpha) {
        Memory m;return owns(model)&&m.read(model.component+0xf4,&alpha,4)&&std::isfinite(alpha)&&alpha>=0.f&&alpha<=1.f;
    }
    bool opacity(const backbow::Model& model,float alpha) {
        float now{};if(!std::isfinite(alpha)||alpha<0||alpha>1||!value(model,now))return false;
        if(now==alpha)return true;
        // Same native material setter as accepted meditation EquipmentApi.
        // Deliberately no component-enable, transform, scene, or FX calls.
        using Set=void(*)(Address,const float*);
        reinterpret_cast<Set>(image_base+0x2d8c080)(model.component,&alpha);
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
    Memory m;backbow::Snapshot s{};
    if(!backbow::read(m,image_base,s)){++unavailable_frames;last_pose=0;return;}
    Api api;
    for(unsigned i=0;i<s.models.size();++i) {
        const auto& model=s.models[i];
        if(!model.record||!model.enabled||model.opacity==0.f||!backbow::on_back(model.socket.data(),model.pivot.data()))continue;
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
       ||!code(0xad2581,"498b4560c5fa104864")
       ||!code(0xad26b8,"488d55c74c8b7d7f")
       ||!code(0x2d8c080,"48895c24084889742410574883ec30488bf9488db1f4000000c5fa1002c5f82e")) {
        status=2;return 2;
    }
    constexpr unsigned char pre[]={0x49,0x8b,0x45,0x60,0xc5,0xfa,0x10,0x48,0x64};
    constexpr unsigned char post[]={0x48,0x8d,0x55,0xc7,0x4c,0x8b,0x7d,0x7f};
    auto a=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(image_base+0xad2581),pre,9,
      [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+0xad2581),before,safetyhook::MidHook::StartDisabled);},preparation,1);
    if(!a){status=4;return 3;}
    auto b=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(image_base+0xad26b8),post,8,
      [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+0xad26b8),after,safetyhook::MidHook::StartDisabled);},preparation,2);
    if(!b){status=4;return 4;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){status=4;return 5;}
    before_hook=new safetyhook::MidHook(std::move(*a));after_hook=new safetyhook::MidHook(std::move(*b));
    // Disjoint from lantern pre/post and idle-action return-site guards.
    if(!before_hook->enable()||!after_hook->enable()){(void)before_hook->disable();(void)after_hook->disable();status=4;return 6;}
    ready.store(true,std::memory_order_release);status=3;return 0;
}
}
extern "C" __declspec(dllexport) unsigned BackBowVisibilityStatus(){return status.load();}
extern "C" __declspec(dllexport) unsigned BackBowVisibilityFailed(){return failed.load();}
extern "C" __declspec(dllexport) unsigned BackBowVisibilityPose(){return last_pose.load();}
extern "C" __declspec(dllexport) unsigned long long BackBowHiddenFrames(){return hidden_frames.load();}
extern "C" __declspec(dllexport) unsigned long long BackBowRaisedFrames(){return raised_frames.load();}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID) {
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,nullptr,0,nullptr);if(t)CloseHandle(t);else status=4;}
    return TRUE;
}
