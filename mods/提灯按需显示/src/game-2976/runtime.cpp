#include "vendor/observer_host.hpp"
#include "vendor/prepare_hook.hpp"
#include "lantern_memory.hpp"
#include "lantern_fx.hpp"
#include "lantern_transition.hpp"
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
safetyhook::MidHook *socket_hook{};
std::atomic_flag visibility_busy=ATOMIC_FLAG_INIT;
std::atomic<unsigned long long> socket_seen{},socket_hidden{},socket_foreign_thread{},socket_rejected{},socket_busy{};
struct VisibilityLock {
    bool held{!visibility_busy.test_and_set(std::memory_order_acquire)};
    ~VisibilityLock(){if(held)visibility_busy.clear(std::memory_order_release);}
};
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
std::atomic<unsigned long long> flame_frames{},flame_unavailable{};
std::atomic<unsigned> flame_count{};
lantern::fx::Tracker flame_tracker;
struct FlameApi {
 bool owns(const lantern::fx::Effect& e){Memory m;return lantern::fx::owns(m,image_base,e);}
 bool value(const lantern::fx::Effect& e,std::uint8_t& v){Memory m;return owns(e)&&m.read(e.component+0x58,&v,1)&&v<=1;}
 bool set(const lantern::fx::Effect& e,std::uint8_t v){std::uint8_t now{};if(v>1||!value(e,now))return false;if(now==v)return true;using Set=void(*)(Address,const std::uint8_t*);reinterpret_cast<Set>(image_base+0x466130)(e.component,&v);return value(e,now)&&now==v;}
};
void restore_flames(){FlameApi api;if(!flame_tracker.restore(api))failed=1;}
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
void apply_visibility() {
    VisibilityLock lock;if(!lock.held){++socket_busy;return;}
    Api api;
    if(failed.load()){
        for(auto& lease:leases)lease.restore(api);
        restore_flames();return;
    }
    Memory m;lantern::Snapshot s{};
    if(!lantern::read(m,image_base,s)){
        ++unavailable_frames;last_pose=0;
        for(auto& lease:leases)if(!lease.restore(api))failed=1;
        restore_flames();return;
    }
    const auto p=lantern::pose(s.models[0].socket.data(),s.models[0].pivot.data());
    last_pose=unsigned(p);
    if(p==lantern::Pose::unknown){
        ++unavailable_frames;
        for(auto& lease:leases)if(!lease.restore(api))failed=1;
        restore_flames();return;
    }
    for(unsigned i=0;i<s.models.size();++i) {
        const auto& model=s.models[i];
        // The named waist ring stays on B_WeaponIn_L_00 when the body moves
        // to the hand. The body and wagon ring are visible only while raised.
        const bool hide=p==lantern::Pose::stowed||i==1;
        if(!hide||!model.record||!model.enabled){
            if(!leases[i].restore(api))failed=1;
            continue;
        }
        if(!lantern::keep_hidden(api,leases[i],model)) {
            failed=1;for(auto& lease:leases)lease.restore(api);return;
        }
    }
    if(failed.load()){for(auto& lease:leases)lease.restore(api);restore_flames();return;}
    if(p==lantern::Pose::raised){++raised_frames;restore_flames();return;}
    Memory fx_memory;std::array<lantern::fx::Effect,16> effects{};unsigned count{};FlameApi flame_api;
    if(!lantern::fx::read(fx_memory,image_base,s.models[0],effects,count)||!flame_tracker.hide(flame_api,effects,count)){++flame_unavailable;restore_flames();}
    else{flame_count=count;++flame_frames;}
    ++hidden_frames;
}
void socket_change(safetyhook::Context& c) {
    if(!ready.load(std::memory_order_acquire)||failed.load())return;
    // Native fecf83f is exactly mov [rcx+258h],eax. No register or socket edits.
    Memory names;std::array<char,64> incoming{};
    if(!lantern::name(names,image_base,std::uint32_t(c.rax),incoming)
       ||std::string_view(incoming.data())!="Physics_ThighR_00_Socket")return;
    Memory m;lantern::Snapshot s{};
    if(!lantern::read(m,image_base,s)){++socket_rejected;return;}
    if(s.models[0].entity!=c.rcx)return;
    ++socket_seen;
    // Until actual event-thread evidence exists, never mutate material on an
    // unverified worker thread. This is an explicit diagnostic refusal.
    if(update_thread.load()!=GetCurrentThreadId()){++socket_foreign_thread;return;}
    VisibilityLock lock;if(!lock.held){++socket_busy;return;}
    Api api;
    const auto result=lantern::prepare_stow(api,leases,s,c.rcx,incoming.data());
    if(result==lantern::Transition::hidden)++socket_hidden;
    else if(result==lantern::Transition::failed){
        failed=1;for(auto& lease:leases)lease.restore(api);restore_flames();
    }else ++socket_rejected;
}
void before(safetyhook::Context&) {
    if(!ready.load(std::memory_order_acquire))return;
    DWORD expected=0;const auto tid=GetCurrentThreadId();
    update_thread.compare_exchange_strong(expected,tid);
    if(update_thread.load()!=tid||in_frame){failed.store(1);return;}
    in_frame=true;
    // Apply the CURRENT attachment before the intervening native updates.
    // Retaining last frame's alpha alone leaves a raised->waist transition visible.
    apply_visibility();
}
void after(safetyhook::Context&) {
    if(!ready.load(std::memory_order_acquire)||update_thread.load()!=GetCurrentThreadId()||!in_frame)return;
    // Re-read after native work; never reuse the pre-update snapshot.
    apply_visibility();
    in_frame=false;
}
DWORD WINAPI worker(void*) {
    status=1;wchar_t exe[32768]{};
    if(!GetModuleFileNameW(nullptr,exe,32768)){status=4;return 1;}
    image_base=Address(GetModuleHandleW(nullptr));std::wstring filename(exe);
    filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
       ||!code(0xad2592,"498b5560498b4518488b4860c5fa105268c5fa104a64488b8988100000e8bc7aa002")
       ||!code(0xad25ee,"0f84b6000000")
       ||!code(0x26d5460,"e9aba37f0d")
       ||!code(0xfecf810,"40535541544883ec408b024989d48b99580200004889cd39c30f841e01000048897c247031ff4c897c2430895c2460898158020000")
       ||!code(0x466130,"4883ec28f6411a02440fb6027409448841584883c428c3")
       ||!code(0x2d8c080,"48895c24084889742410574883ec30488bf9488db1f4000000c5fa1002c5f82e")) {
        status=2;return 2;
    }
    Memory fx_guard;Address fx_on{},fx_off{};
    if(!fx_guard.read(image_base+0x5b969f8+0x2e8,&fx_on,8)||fx_on!=image_base+0x2fa0260
       ||!fx_guard.read(image_base+0x5b969f8+0x2f0,&fx_off,8)||fx_off!=image_base+0x2fa0490){status=2;return 2;}
    constexpr unsigned char pre[]={0x49,0x8b,0x55,0x60,0x49,0x8b,0x45,0x18};
    constexpr unsigned char post[]={0x0f,0x84,0xb6,0x00,0x00,0x00};
    auto a=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(image_base+0xad2592),pre,8,
      [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+0xad2592),before,safetyhook::MidHook::StartDisabled);},preparation,1);
    if(!a){status=4;return 3;}
    auto b=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(image_base+0xad25ee),post,6,
      [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+0xad25ee),after,safetyhook::MidHook::StartDisabled);},preparation,2);
    if(!b){status=4;return 4;}
    constexpr unsigned char socket_bytes[]={0x89,0x81,0x58,0x02,0x00,0x00};
    auto c=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(image_base+0xfecf83f),socket_bytes,6,
      [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+0xfecf83f),socket_change,safetyhook::MidHook::StartDisabled);},preparation,3);
    if(!c){status=4;return 7;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){status=4;return 5;}
    before_hook=new safetyhook::MidHook(std::move(*a));after_hook=new safetyhook::MidHook(std::move(*b));
    socket_hook=new safetyhook::MidHook(std::move(*c));
    // Both sites must be active before any override. The original CALL and its
    // return address a55ebc are untouched, preserving meditation's caller guard.
    // edc is also beyond idle-actions' complete startup byte-check window,
    // allowing either ASI initialization order without blocking that mod.
    if(!before_hook->enable()||!after_hook->enable()||!socket_hook->enable()){
        const auto x=before_hook->disable();const auto y=after_hook->disable();const auto z=socket_hook->disable();
        status=(x&&y&&z)?4:5;return 6;
    }
    ready.store(true,std::memory_order_release);status=3;return 0;
}
}
extern "C" __declspec(dllexport) unsigned LanternVisibilityStatus(){return status.load();}
extern "C" __declspec(dllexport) unsigned LanternVisibilityFailed(){return failed.load();}
extern "C" __declspec(dllexport) unsigned LanternVisibilityPose(){return last_pose.load();}
extern "C" __declspec(dllexport) unsigned long long LanternHiddenFrames(){return hidden_frames.load();}
extern "C" __declspec(dllexport) unsigned long long LanternRaisedFrames(){return raised_frames.load();}
extern "C" __declspec(dllexport) unsigned long long LanternSocketSeen(){return socket_seen.load();}
extern "C" __declspec(dllexport) unsigned long long LanternSocketHidden(){return socket_hidden.load();}
extern "C" __declspec(dllexport) unsigned long long LanternSocketForeignThread(){return socket_foreign_thread.load();}
extern "C" __declspec(dllexport) unsigned long long LanternSocketRejected(){return socket_rejected.load();}
extern "C" __declspec(dllexport) unsigned long long LanternSocketBusy(){return socket_busy.load();}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID) {
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,nullptr,0,nullptr);if(t)CloseHandle(t);else status=4;}
    return TRUE;
}
