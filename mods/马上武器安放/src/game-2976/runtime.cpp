#include "observer_host.hpp"
#include "prepare_hook.hpp"
#include "process_patch_guard.hpp"
#include "native_api.hpp"
#include "frame_trace.hpp"
#include "phase_trace.hpp"
#include "draw_fade.hpp"
#include "transition_trace.hpp"
#include "waist_hide.hpp"
#include <atomic>
#include <cstdio>
#include <string>
namespace {
using namespace mounted;
Address base{};HINSTANCE self{};
std::atomic<unsigned> status{},failure{},mode{},thread{};
std::atomic<unsigned long long> before_count{},after_count{},placed_count{},hand_count{},unavailable{};
std::atomic<bool> ready{};
thread_local bool in_frame{};
Session session;Settings settings;
DrawFade draw_fade;std::atomic<unsigned> fade_fault{};
TransitionEase transition_ease;std::atomic<unsigned> ease_fault{};
WaistHide waist_hide;std::atomic<unsigned> waist_fault{};
std::atomic<unsigned long long> waist_frames{},waist_unavailable{};
void restore_waist(){NativeApi api{base};if(!waist_hide.restore(api))waist_fault=1;}
void update_waist(){
    if(failure.load()||waist_fault.load()){restore_waist();return;}
    Memory memory;View<Memory> view{memory,base};WaistModels models{};
    if(!waist_snapshot(view,models)){++waist_unavailable;restore_waist();return;}
    NativeApi api{base};if(!waist_hide.apply(api,models))waist_fault=1;else ++waist_frames;
}
TransitionTrace transition_trace;std::atomic<unsigned long long> fade_clock_frames{};
void restore_fade(){NativeApi api{base};if(!draw_fade.restore(api))fade_fault=1;}
BoneBinding bone_binding;BoneFollower bone_follower;
std::atomic<unsigned long long> bone_frames{},bone_fallback{};
std::array<std::atomic<unsigned long long>,13> bone_reasons{};
FrameTrace frame_trace;
PhaseTrace phase_trace;std::array<Model,2> observed_models{};
std::atomic<unsigned long long> event_before_count{},event_after_count{},event_other_thread{};
void phase(unsigned value){
    // Keep long idle periods from exhausting the trace before the user draws.
    // Event boundaries (5/6) and immediate repair (7) are always recorded.
    if(value<=4&&after_count.load()%10)return;
    for(unsigned i=0;i<observed_models.size();++i){Memory memory;View<Memory> view{memory,base};
        capture_phase(view,phase_trace,observed_models[i],value,i,GetTickCount64(),after_count.load());}
}
void trace(unsigned result,unsigned stage,const Model& m){
    std::uint32_t x{},y{},z{};std::memcpy(&x,&m.original.position[0],4);std::memcpy(&y,&m.original.position[1],4);std::memcpy(&z,&m.original.position[2],4);
    frame_trace.push({GetTickCount64(),after_count.load(),result,stage,m.entity,
        std::uint64_t(m.sockets[0])|(std::uint64_t(m.sockets[1])<<32),
        std::uint64_t(m.inherit[0])|(std::uint64_t(m.inherit[1])<<8)|(std::uint64_t(m.inherit[2])<<16),
        x,y,z,unsigned(m.pose),bone_frames.load()});
}
survival::PreparationStatus preparation;
safetyhook::MidHook *pre_hook{},*post_hook{};
safetyhook::MidHook *event_pre_hook{},*event_post_hook{};
struct LastError {DWORD value=GetLastError();~LastError(){SetLastError(value);}};
void place_current(bool event);
thread_local unsigned event_depth{};
thread_local Address event_actor{};
thread_local bool event_repair{};
void event_probe(safetyhook::Context& c,unsigned value){
    LastError saved;
    if(!ready.load(std::memory_order_acquire))return;
    // Keep the queue single-producer. Never touch cached models on another thread.
    if(thread.load()!=GetCurrentThreadId()){++event_other_thread;return;}
    Address actor=c.rbx;
    if(value==6){Memory memory;if(!memory.read(c.rbp-0x29,&actor,sizeof(actor)))return;}
    if(!actor||(actor!=observed_models[0].actor&&actor!=waist_hide.actor()&&actor!=event_actor))return;
    if(value==5)++event_before_count;else ++event_after_count;
    phase(value);
    if(value==5){
        if(++event_depth!=1)return;
        event_actor=actor;
        restore_fade();
        restore_waist(); // Release before native draw changes the main sword socket.
        event_repair=!in_frame&&!failure.load();
        if(event_repair){NativeApi api{base};if(!session.restore(api)){failure=2;event_repair=false;}}
    }else{
        if(!event_depth)return;
        if(event_depth==1&&event_repair&&!failure.load()){place_current(true);update_waist();}
        --event_depth;
        if(!event_depth)event_actor=0;
    }
}
void event_before(safetyhook::Context& c){event_probe(c,5);}
void event_after(safetyhook::Context& c){event_probe(c,6);}
bool code(Address rva,const char* hex){
    auto n=std::strlen(hex)/2;unsigned char wanted[64]{},seen[64]{};
    if(n>64)return false;
    for(unsigned i=0;i<n;++i){unsigned v{};if(std::sscanf(hex+i*2,"%2x",&v)!=1)return false;wanted[i]=static_cast<unsigned char>(v);}
    Memory m;return m.read(base+rva,seen,n)&&std::memcmp(seen,wanted,n)==0;
}
void before(safetyhook::Context&){
    LastError saved;
    if(!ready.load(std::memory_order_acquire))return;
    auto tid=GetCurrentThreadId();unsigned empty=0;thread.compare_exchange_strong(empty,tid);
    if(thread.load()!=tid||in_frame){failure=1;return;}
    in_frame=true;++before_count;
    if(failure.load()||fade_fault.load())restore_fade();
    if(failure.load()||waist_fault.load())restore_waist();
    if(failure.load()||ease_fault.load()){NativeApi api{base};if(!transition_ease.clear(api))ease_fault=1;}
    phase(1);
    NativeApi api{base};if(!session.restore(api))failure=2;
    phase(2);
}
void after(safetyhook::Context&){
    LastError saved;
    if(!ready.load(std::memory_order_acquire)||thread.load()!=GetCurrentThreadId()||!in_frame)return;
    in_frame=false;++after_count;
    phase(3);
    place_current(false);
    update_waist();
}
void place_current(bool event){
    if(failure.load())return;
    Memory memory;Snapshot s{};View<Memory> view{memory,base};
    if(!view.snapshot(s)){restore_fade();draw_fade.cancel();NativeApi api{base};if(!transition_ease.clear(api))ease_fault=1;mode=0;++unavailable;if(!event)trace(0,view.stage,view.diagnostic);return;}
    observed_models=s.models;
    NativeApi api{base};
    if(!ease_fault.load()&&!transition_ease.apply(api,s.models[0]))ease_fault=1;
    {Memory trace_memory;View<Memory> trace_view{trace_memory,base};
     capture_transition(trace_view,transition_trace,s.models[0],GetTickCount64(),after_count.load(),event?1:0);}
    if(!api.resolve_horse(s)){restore_fade();draw_fade.cancel();mode=0;++unavailable;if(!event)trace(3,40,s.models[0]);return;}
    Transform bone{},following{};unsigned bone_reason{};
    const bool bone_ok=api.bone_world(s,bone_binding,bone,&bone_reason);
    if(bone_ok&&!bone_follower.follow(s,bone_binding,bone,following))bone_reason=12;
    if(bone_ok&&bone_reason==0){
        s.horse_pose=following;++bone_frames;
    }else ++bone_fallback; // Preserve the accepted root placement when the bone is unavailable.
    ++bone_reasons[bone_reason];
    if(!session.apply(api,s,settings)){failure=3;if(!event)trace(4,50,s.models[0]);return;}
    if(!fade_fault.load()){
        DrawClock clock{};Memory clock_memory;View<Memory> clock_view{clock_memory,base};
        const bool valid_clock=s.models[0].pose==Pose::hand&&draw_clock(clock_view,s.models[0],clock);
        if(valid_clock)++fade_clock_frames;
        if(!draw_fade.apply(api,s.models[0],valid_clock?&clock:nullptr))fade_fault=1;
        if(valid_clock){
            Memory r;View<Memory> v{r,base};Address render{},handle{},item{},pool{},rows{};
            std::uint32_t index{},opacity_bits{},packed{};
            if(v.read(s.models[0].component+0xf4,opacity_bits)&&v.ptr(s.models[0].component+0xb8,render)
               &&v.ptr(render+0xb8,handle)&&v.ptr(handle,item)&&v.ptr(item+0x20,pool)
               &&v.read(item+0x30,index)&&index<1000000&&v.ptr(pool+0x30,rows)&&v.read(rows+index*80+0x1c,packed)){
                std::uint32_t time_bits{};std::memcpy(&time_bits,&clock.current,4);
                transition_trace.push({GetTickCount64(),after_count.load(),130,s.models[0].component,
                    opacity_bits,packed,clock.request,time_bits,draw_fade.writes.load(),draw_fade.foreign_writes.load(),0,0});
            }
        }
    }
    phase(event?7:4);
    mode=s.models[0].pose==Pose::hand?2:1;
    if(mode==2)++hand_count;
    ++placed_count;
    if(!event)trace(mode.load(),0,s.models[0]);
}
bool configuration(){
    wchar_t path[32768]{};if(!GetModuleFileNameW(self,path,32768))return false;
    std::wstring ini(path);auto slash=ini.find_last_of(L"\\/");if(slash==std::wstring::npos)return false;
    ini=ini.substr(0,slash+1)+L"MaShangWuQiAnFang.ini";
    auto get=[&](const wchar_t* key,const wchar_t* fallback){wchar_t text[64]{};
        GetPrivateProfileStringW(L"Placement",key,fallback,text,64,ini.c_str());wchar_t* end{};
        float v=std::wcstof(text,&end);return end!=text&&*end==0?v:NAN;};
    settings={get(L"LeftMeters",L"0.163"),get(L"ForwardMeters",L"-0.023"),get(L"HeightMeters",L"1.694"),
              get(L"ForwardTiltDegrees",L"15"),get(L"OutwardTiltDegrees",L"-14.4"),get(L"FaceDegrees",L"6.4")};
    return valid(settings);
}
void log(const char* event){
    // Explicit project output. Never derive a writable path from the game DLL directory.
    constexpr auto path=L"E:\\RED MOD\\mods\\马上武器安放\\research\\runtime\\MaShangWuQiAnFang.jsonl";
    HANDLE f=CreateFileW(path,FILE_APPEND_DATA,FILE_SHARE_READ|FILE_SHARE_WRITE,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(f==INVALID_HANDLE_VALUE)return;
    char buf[640]{};int n=std::snprintf(buf,sizeof(buf),
      "{\"event\":\"%s\",\"version\":\"0.2.20\",\"pid\":%lu,\"status\":%u,\"failure\":%u,\"mode\":%u,\"before\":%llu,\"after\":%llu,\"placed\":%llu,\"hand\":%llu,\"unavailable\":%llu,\"bone_frames\":%llu,\"bone_fallback\":%llu,\"prepare_error\":%u}\n",
      event,GetCurrentProcessId(),status.load(),failure.load(),mode.load(),before_count.load(),after_count.load(),placed_count.load(),hand_count.load(),unavailable.load(),bone_frames.load(),bone_fallback.load(),preparation.error.load());
    DWORD done{};if(n>0&&n<int(sizeof(buf)))WriteFile(f,buf,DWORD(n),&done,nullptr);
    n=std::snprintf(buf,sizeof(buf),"{\"event\":\"bone_reasons\",\"version\":\"0.2.20\",\"pid\":%lu,\"counts\":[",GetCurrentProcessId());
    for(unsigned i=0;i<bone_reasons.size()&&n>0&&n<int(sizeof(buf));++i)
        n+=std::snprintf(buf+n,sizeof(buf)-n,"%s%llu",i?",":"",bone_reasons[i].load());
    if(n>0&&n+3<int(sizeof(buf))){buf[n++]=']';buf[n++]='}';buf[n++]='\n';WriteFile(f,buf,DWORD(n),&done,nullptr);}
    n=std::snprintf(buf,sizeof(buf),"{\"event\":\"phase_trace\",\"version\":\"0.2.20\",\"pid\":%lu,\"event_before\":%llu,\"event_after\":%llu,\"other_thread\":%llu,\"dropped\":%llu}\n",
        GetCurrentProcessId(),event_before_count.load(),event_after_count.load(),event_other_thread.load(),phase_trace.dropped.load());
    if(n>0&&n<int(sizeof(buf)))WriteFile(f,buf,DWORD(n),&done,nullptr);
    n=std::snprintf(buf,sizeof(buf),"{\"event\":\"draw_fade\",\"version\":\"0.2.20\",\"pid\":%lu,\"clock_frames\":%llu,\"fault\":%u,\"transition_dropped\":%llu}\n",
        GetCurrentProcessId(),fade_clock_frames.load(),fade_fault.load(),transition_trace.dropped.load());
    if(n>0&&n<int(sizeof(buf)))WriteFile(f,buf,DWORD(n),&done,nullptr);
    n=std::snprintf(buf,sizeof(buf),"{\"event\":\"fade_ease_detail\",\"version\":\"0.2.20\",\"pid\":%lu,\"writes\":%u,\"foreign_opacity\":%u,\"ease_starts\":%u,\"ease_completed\":%u,\"ease_abandoned\":%u,\"ease_fault\":%u}\n",
        GetCurrentProcessId(),draw_fade.writes.load(),draw_fade.foreign_writes.load(),transition_ease.starts.load(),transition_ease.completed.load(),transition_ease.abandoned.load(),ease_fault.load());
    if(n>0&&n<int(sizeof(buf)))WriteFile(f,buf,DWORD(n),&done,nullptr);
    n=std::snprintf(buf,sizeof(buf),"{\"event\":\"waist_hide\",\"version\":\"0.2.20\",\"pid\":%lu,\"frames\":%llu,\"unavailable\":%llu,\"hides\":%llu,\"restores\":%llu,\"foreign\":%llu,\"fault\":%u}\n",
        GetCurrentProcessId(),waist_frames.load(),waist_unavailable.load(),waist_hide.hides.load(),waist_hide.restores.load(),waist_hide.foreign.load(),waist_fault.load());
    if(n>0&&n<int(sizeof(buf)))WriteFile(f,buf,DWORD(n),&done,nullptr);
    CloseHandle(f);
}
unsigned initialize(){
    status=1;wchar_t path[32768]{};if(!GetModuleFileNameW(nullptr,path,32768))return 4;
    std::wstring exe(path);auto slash=exe.find_last_of(L"\\/");
    if(exe.substr(slash+1)!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(path))return 2;
    base=Address(GetModuleHandleW(nullptr));
    if(!configuration())return 5;
    redmod::ProcessPatchGuard guard;if(!guard)return 4;
    if(!code(0xad255e,"498b4d18c5fa104a64488b4958e88065f302")
       ||!code(0xad26e2,"4c8d355f37c5044c8975c7488d4dc7e88a")
       ||!code(0x26d4b40,"488bc4488958084889681048897018574881ece0000000c5f82970e8c5f82978")
       ||!code(0x26d4f60,"e97bfc7e0de065f60f81ff0a06020f8808c8a40065e97bc9e7006d1b0827e902")
       ||!code(0xfec4be0,"48895c24084889742410574883ec50c5fc100ac5fb1042208b4228410fb6f1c5")
       ||!code(0x26d3840,"4c8bdc55415641574881ec90000000488b81800000004c8bf2488be94885c074")
       ||!code(0x2d2f130,"48895c2408574881eca0000000")
       ||!code(0x2d8c080,"48895c24084889742410574883ec30488bf9488db1f4000000c5fa1002c5f82e")
       
       ||!code(0x1325922,"c5fa10050ad6a404c4c1782fc07617c5ba59059bdaa404c4c17a59c8c4c17259c0e9df030000c4c1")
       ||!code(0x132594a,"3a58c0c5fa5c156bd9a404c5ba5c0557d7a404c5fa59cac5f259d2c5ea580547d7a404e9b5030000")
       ||!code(0x1325d1c,"c4c17828c0eb04")
       ||!code(0x1325d60,"22593201")
       ||!code(0x1325db8,"1c5d3201")
       ||!code(0x2d2f400,"48895c2408488974241048897c241855488bec4881ec80000000")
       ||!code(0x2debf90,"4889742410574883ec50490fbec0488bfa0fb7d1")
       ||!code(0x6c3b58,"4d8b680841bcffffffff41387517")
       ||!code(0x6c43d6,"488b45678930488b9c24e0000000"))return 6;
    constexpr unsigned char pre[]={0x49,0x8b,0x4d,0x18,0xc5,0xfa,0x10,0x4a,0x64};
    constexpr unsigned char post[]={0x4c,0x8d,0x35,0x5f,0x37,0xc5,0x04};
    auto a=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(base+0xad255e),pre,9,
        [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0xad255e),before,safetyhook::MidHook::StartDisabled);},preparation,1);
    if(!a)return 4;
    auto b=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(base+0xad26e2),post,7,
        [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0xad26e2),after,safetyhook::MidHook::StartDisabled);},preparation,2);
    if(!b)return 4;
    constexpr unsigned char event_pre[]={0x4d,0x8b,0x68,0x08,0x41,0xbc,0xff,0xff,0xff,0xff};
    constexpr unsigned char event_post[]={0x48,0x8b,0x45,0x67,0x89,0x30};
    auto ep=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(base+0x6c3b58),event_pre,10,
        [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x6c3b58),event_before,safetyhook::MidHook::StartDisabled);},preparation,3);
    if(!ep)return 4;
    auto ea=survival::prepare_exact<safetyhook::MidHook>(reinterpret_cast<void*>(base+0x6c43d6),event_post,6,
        [&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x6c43d6),event_after,safetyhook::MidHook::StartDisabled);},preparation,4);
    if(!ea)return 4;
    HMODULE pin{};if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&before),&pin))return 4;
    pre_hook=new safetyhook::MidHook(std::move(*a));post_hook=new safetyhook::MidHook(std::move(*b));
    event_pre_hook=new safetyhook::MidHook(std::move(*ep));event_post_hook=new safetyhook::MidHook(std::move(*ea));
    if(!pre_hook->enable()||!post_hook->enable()||!event_pre_hook->enable()||!event_post_hook->enable()){
        const auto a_disabled=pre_hook->disable(),b_disabled=post_hook->disable();
        const auto ep_disabled=event_pre_hook->disable(),ea_disabled=event_post_hook->disable();
        if(!a_disabled||!b_disabled||!ep_disabled||!ea_disabled)failure=4;
        return 4;
    }
    ready.store(true,std::memory_order_release);return 3;
}
DWORD WINAPI worker(void*){
    status=initialize();log(status==3?"ready":"initialization_refused");
    HANDLE capture=INVALID_HANDLE_VALUE;
    if(status==3){wchar_t path[300]{};std::swprintf(path,300,L"E:\\RED MOD\\mods\\马上武器安放\\research\\runtime\\frames-0.2.20-%lu-%llu.bin",GetCurrentProcessId(),GetTickCount64());
        capture=CreateFileW(path,GENERIC_WRITE,FILE_SHARE_READ,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);}
    HANDLE transitions=INVALID_HANDLE_VALUE;unsigned transition_written=0;
    if(status==3){wchar_t path[300]{};std::swprintf(path,300,L"E:\\RED MOD\\mods\\马上武器安放\\research\\runtime\\transitions-0.2.20-%lu-%llu.bin",GetCurrentProcessId(),GetTickCount64());
        transitions=CreateFileW(path,GENERIC_WRITE,FILE_SHARE_READ,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);}
    unsigned ticks=0,written=0;
    HANDLE phases=INVALID_HANDLE_VALUE;unsigned phase_written=0;
    if(status==3){wchar_t path[300]{};std::swprintf(path,300,L"E:\\RED MOD\\mods\\马上武器安放\\research\\runtime\\phases-0.2.20-%lu-%llu.bin",GetCurrentProcessId(),GetTickCount64());
        phases=CreateFileW(path,GENERIC_WRITE,FILE_SHARE_READ,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);}
    while(status==3){Sleep(250);FrameTrace::Record record;
        while(transition_trace.pop(record))if(transitions!=INVALID_HANDLE_VALUE&&transition_written<300000){DWORD done{};
            if(!WriteFile(transitions,record.data(),sizeof(record),&done,nullptr)||done!=sizeof(record)){CloseHandle(transitions);transitions=INVALID_HANDLE_VALUE;}else ++transition_written;}
        while(frame_trace.pop(record))if(capture!=INVALID_HANDLE_VALUE&&written<300000){DWORD done{};
            if(!WriteFile(capture,record.data(),sizeof(record),&done,nullptr)||done!=sizeof(record)){CloseHandle(capture);capture=INVALID_HANDLE_VALUE;}else ++written;}
        while(phase_trace.pop(record))if(phases!=INVALID_HANDLE_VALUE&&phase_written<300000){DWORD done{};
            if(!WriteFile(phases,record.data(),sizeof(record),&done,nullptr)||done!=sizeof(record)){CloseHandle(phases);phases=INVALID_HANDLE_VALUE;}else ++phase_written;}
        if(++ticks%20==0){if(capture!=INVALID_HANDLE_VALUE)FlushFileBuffers(capture);if(phases!=INVALID_HANDLE_VALUE)FlushFileBuffers(phases);if(transitions!=INVALID_HANDLE_VALUE)FlushFileBuffers(transitions);log(failure?"safe_stop":"counters");}
    }
    if(capture!=INVALID_HANDLE_VALUE)CloseHandle(capture);
    if(phases!=INVALID_HANDLE_VALUE)CloseHandle(phases);
    if(transitions!=INVALID_HANDLE_VALUE)CloseHandle(transitions);
    return 0;
}
}
extern "C" __declspec(dllexport) unsigned MaShangWuQiAnFangStatus(){return status.load();}
extern "C" __declspec(dllexport) unsigned MaShangWuQiAnFangFailure(){return failure.load();}
extern "C" __declspec(dllexport) unsigned long long MaShangWuQiAnFangPlacedFrames(){return placed_count.load();}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){self=module;DisableThreadLibraryCalls(module);
        HANDLE t=CreateThread(nullptr,0,worker,nullptr,0,nullptr);if(t)CloseHandle(t);else status=4;}
    return TRUE;
}
