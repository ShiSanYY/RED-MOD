// Included in the fixed sequence trial's anonymous namespace. Uses only the
// established body submit context; no animation calls in finalizer or worker.
namespace native=meditation::native;
namespace sit=meditation::sequence_sit;
using SitSubmit=std::uint32_t(*)(void*,const native::Request98*);
std::atomic<SitSubmit> sit_original{};
safetyhook::InlineHook* sit_hook{};
native::RequestApi sit_api;
sit::Handoff sit_handoff;
std::atomic<bool> sit_finish_pending{},sit_stop{};
std::atomic<std::uint64_t> sit_finalizer_at{};
std::atomic_flag sit_busy=ATOMIC_FLAG_INIT;
Address sit_owned_world{};
std::uint32_t sit_owned_handle{};
struct SitMemory {
    std::size_t used{};
    bool read(Address at,void* out,std::size_t n) noexcept {
        if(at<0x10000||!n||n>512||at>0x800000000000ULL-n||used+n>65536)return false;
        used+=n;SIZE_T done{};
        return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(at),out,n,&done)&&done==n;
    }
};
void sit_note(const char* name,int channel=-1,std::uint32_t id=0xffffffffu){
    TrialRecord r{};r.context=owned;r.context.stage_key=owned_key.load(std::memory_order_acquire);
    r.context.tick=GetTickCount64();r.context.thread=GetCurrentThreadId();r.context.caller=0;
    r.native_return_tick=sit_finalizer_at.load(std::memory_order_acquire);
    r.event=name;r.clip_channel=channel;r.clip_key=0x377b9c4d;r.clip_id=id;publish(r);
}
bool sit_foreground(){DWORD pid{};GetWindowThreadProcessId(GetForegroundWindow(),&pid);return pid==GetCurrentProcessId();}
#ifdef SEQUENCE_BACKGROUND_PLAYBACK
std::atomic<bool> sit_allow_background{};
bool sit_playback_allowed(){return meditation::playback_input(sit_allow_background.load(std::memory_order_acquire),sit_foreground(),false).may_play;}
#else
bool sit_playback_allowed(){return sit_foreground();}
#endif
bool sit_direction(){
#ifdef SEQUENCE_BACKGROUND_PLAYBACK
    if(!sit_foreground())return false;
#endif
    constexpr int keys[]={'W','A','S','D',VK_UP,VK_LEFT,VK_DOWN,VK_RIGHT};for(int key:keys)if(GetAsyncKeyState(key)&0x8000)return true;return false;
}
bool sit_code(){
    return code(0x2d99d10,"48895c2408574883ec30488b8100020000488bfa488bd94885c0740680781501")
        &&code(0xa581e9,"e8221b3402c5f857c0c5f82ff07675488b8388000000488b4808488b4168488b")
        &&code(0x467330,"48895c2408488974241048897c241841564883ec200fb602488bf28801488bf9")
        &&code(0x47b6e0,"48895c2410574883ec20488b39488bd9488b0a488d1546a25e0648890b483bca")
        &&code(0x474530,"48895c2408574883ec20488bfa488bd9483bd17464488b09483b0a745c4885c9")
        &&code(0x38ad90,"4883ec28488bc1488b094885c9744648c700000000008079140048895c242074")
        &&code(0x394db0,"48895c24104889742418574883ec20488b19488d35770b6d06488bf9483bde74");
}
void sit_bind_api(){
    sit_api={reinterpret_cast<void*>(image_base+0x6a65940),
        reinterpret_cast<decltype(sit_api.copy)>(image_base+0x467330),
        reinterpret_cast<decltype(sit_api.assign_name)>(image_base+0x47b6e0),
        reinterpret_cast<decltype(sit_api.assign_reference)>(image_base+0x474530),
        reinterpret_cast<decltype(sit_api.release_reference)>(image_base+0x38ad90),
        reinterpret_cast<decltype(sit_api.release_name)>(image_base+0x394db0)};
}
#ifdef SEQUENCE_IMMEDIATE_SIT
#ifdef SEQUENCE_SIT_TO_SEATED
#include "sequence_native_boundary.inl"
#endif
#ifdef SEQUENCE_SIT_FEEDBACK
#include "sequence_sit_feedback.inl"
#endif
#include "sequence_immediate_sit.inl"
#ifdef SEQUENCE_SIT_TO_SEATED
#ifdef SEQUENCE_NATIVE_STATE
#include "sequence_native_state.inl"
#else
#include "sequence_to_seated.inl"
#endif
#endif
#else
void sit_after_update(Address system){
    if(!sit_finish_pending.exchange(false,std::memory_order_acq_rel))return;
    Memory memory;trial::Context current{};Address world{};
    if(sit_stop.load(std::memory_order_acquire)||!sit_foreground()||sit_direction()
        ||!trial::current(memory,image_base,system,current)||current.objects.actor!=owned.actor
        ||current.objects.manager!=owned.manager||current.objects.system!=owned.system
        ||current.fields.actor!=sit_owned_handle||!memory.read(image_base+0x6d69190,&world,8)||world!=sit_owned_world){
        sit_note("sit_handoff_refused_context");return;
    }
    const sit::Identity identity{owned.actor,world,owned.manager,owned.system,sit_owned_handle};
    // Reaching here means the matching finalizer AND the enclosing native
    // update have returned, and the stage queues are empty in fresh context.
    if(sit_handoff.arm({true,true,true,true,true,0},identity,GetTickCount64()))sit_note("sit_handoff_armed");
}
struct SitBusyGuard {~SitBusyGuard(){sit_busy.clear(std::memory_order_release);}};
struct SitLease {
    void* value{};
    explicit SitLease(Address p){void* incoming=reinterpret_cast<void*>(p);sit_api.assign_reference(&value,&incoming);}
    ~SitLease(){sit_api.release_reference(&value);}
};
__attribute__((noinline)) std::uint32_t sit_replacement(void* receiver,const native::Request98* request){
    const auto next=sit_original.load(std::memory_order_acquire);
    if(sit_handoff.state()!=sit::Handoff::pending||!request
        ||reinterpret_cast<Address>(__builtin_return_address(0))!=image_base+0xa581ee
        ||sit_busy.test_and_set(std::memory_order_acquire))return next(receiver,request);
    SitBusyGuard guard;
    if(sit_stop.load(std::memory_order_acquire)){sit_handoff.cancel();return next(receiver,request);}
    if(!sit_handoff.candidate(GetTickCount64(),sit_foreground(),sit_direction())||!sit_handoff.unused(request->channel))return next(receiver,request);
    if(request->reference70||request->reference80||!request->clip.name_space||!request->clip.resource)return next(receiver,request);
    for(auto flag:request->flags40)if(flag)return next(receiver,request);
    SitMemory memory;native::ClipResolver<SitMemory>::Result resolved{};
    try{resolved=native::ClipResolver(memory,image_base).resolve(reinterpret_cast<Address>(receiver),*request,native::TrialClip::SitDown);}
    catch(const native::ResolveFailure&){return next(receiver,request);}
    Memory context_memory;trial::Context current{};
    if(!trial::current(context_memory,image_base,owned.system,current)){sit_handoff.cancel();return next(receiver,request);}
    sit::Identity identity{resolved.actor,resolved.world,current.objects.manager,current.objects.system,current.fields.actor};
    if(current.objects.actor!=resolved.actor||sit_stop.load(std::memory_order_acquire)){sit_handoff.cancel();return next(receiver,request);}
    if(!sit_handoff.reserve(request->channel,identity,GetTickCount64()))return next(receiver,request);
    SitLease lease(resolved.keep_alive_reference);
    const auto result=native::submit_clip_trial(sit_api,true,*request,resolved.clip,[&](const native::Request98& copy){return next(receiver,&copy);});
    const bool accepted=result.status==native::TrialStatus::SubmittedReplacement;
    sit_note(accepted?"sit_native_accepted":"sit_native_rejected",request->channel,result.native_result);
    sit_handoff.accepted(accepted);return result.native_result;
}
void sit_poll(){
    sit_handoff.expire(GetTickCount64());
    if(sit_handoff.state()==sit::Handoff::pending&&!sit_foreground())sit_handoff.cancel();
    static bool terminal_reported{};
    const auto state=sit_handoff.state();
    if(!terminal_reported&&(state==sit::Handoff::complete||state==sit::Handoff::cancelled)){
        terminal_reported=true;sit_note(state==sit::Handoff::complete?"sit_handoff_complete":"sit_handoff_cancelled");
    }
}
#endif
