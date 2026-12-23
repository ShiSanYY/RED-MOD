std::atomic<native::ClockAdvance> boundary_original{};
safetyhook::InlineHook* boundary_hook{};
std::array<native::BoundaryWatch,2> boundary_watches;
std::atomic<bool> boundary_active{};
native::PreparedSitPair* seated_pair{};
enum class SeatedPhase {idle,capturing,await_boundary,await_install,complete,cancelled};
SeatedPhase seated_phase{SeatedPhase::idle};
std::uint64_t seated_deadline{},seated_boundary_at{};
void seated_prepare();bool seated_capture(const native::Request98&);void seated_submitted();void seated_after_update(Address);
void boundary_note(const char* name,int channel,const native::ClipClockSample& sample,std::uint64_t returned=0){
    TrialRecord r{};r.context=owned;r.context.stage_key=owned_key.load(std::memory_order_acquire);
    r.context.tick=GetTickCount64();r.context.thread=GetCurrentThreadId();r.context.caller=0;r.event=name;
    r.clip_channel=channel;r.clip_key=sample.key;r.clip_id=sample.id;r.expected_clip_id=sample.id;
    r.clip_clock=sample.clock;r.clip_previous=sample.previous;r.clip_current=sample.current;r.clip_end=sample.end;
    r.clip_wrap=sample.wrap;r.clip_boundary=sample.boundary_flag;r.native_return_tick=returned;publish(r);
}
void bind_sit_boundary(const native::ClipClockSample& sample){
    if(sample.channel<0||sample.channel>1||sample.key!=0x377b9c4d)return;
    if(boundary_watches[sample.channel].arm(sample)){
        boundary_active.store(true,std::memory_order_release);boundary_note("sit_native_boundary_bound",sample.channel,sample);
    }
}
__attribute__((noinline)) Address boundary_advance(Address clock,float a,float b,Address notify,Address output){
#ifdef SEQUENCE_REPEATABLE
    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return boundary_original.load()(clock,a,b,notify,output);
#endif
    const auto next=boundary_original.load(std::memory_order_acquire);
    if(!boundary_active.load(std::memory_order_acquire))return next(clock,a,b,notify,output);
    for(auto& watch:boundary_watches){
        if(!watch.matches(clock)||watch.busy.test_and_set(std::memory_order_acquire))continue;
        struct Guard {native::BoundaryWatch& w;~Guard(){w.busy.clear(std::memory_order_release);}} guard{watch};
        return native::probe_advance(next,[&](Address at,native::ClipClockSample& value){
            const auto error=GetLastError();SitMemory memory;
            const bool ok=native::read_advance_sample(memory,image_base,at,watch.expected.player,value);
            SetLastError(error);return ok;
        },[&](const auto&,const native::ClipClockSample& after){
            const auto error=GetLastError();const auto tick=GetTickCount64();
            if(boundary_active.load(std::memory_order_acquire)&&watch.finish(tick))
                boundary_note("sit_native_update_crossed_end_returned",after.channel,after,tick);
            SetLastError(error);
        },watch.expected,clock,a,b,notify,output);
    }
    return next(clock,a,b,notify,output);
}
bool boundary_code(){return code(0x2d99510,"405641574881ec98000000c5fa1099f0000000c57829542440c4412857d2c578");}
