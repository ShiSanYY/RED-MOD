// Alternative to waiting for idle AFTER the dance. Templates are captured
// beforehand; both sit channels are submitted on the matching native update
// immediately following the actual finalizer. Experimental until game-tested.
enum class SitPhase : unsigned {idle,preparing,playing,complete,cancelled};
std::atomic<SitPhase> sit_phase{SitPhase::idle};
std::atomic<std::uint64_t> sit_deadline{};
std::atomic<const char*> sit_stop_reason{};
// Deliberately not a global owning destructor: release on the verified game
// thread, never from DLL teardown under the loader lock.
native::PreparedSitPair* sit_pair{};
Address sit_receiver{};
unsigned sit_prepare_attempts{};
struct SitBusyGuard {~SitBusyGuard(){sit_busy.clear(std::memory_order_release);}};
struct SitLease {
    void* value{};
    explicit SitLease(Address p){void* incoming=reinterpret_cast<void*>(p);sit_api.assign_reference(&value,&incoming);}
    ~SitLease(){sit_api.release_reference(&value);}
};
void sit_request_stop(const char* reason){
    const char* expected=nullptr;sit_stop_reason.compare_exchange_strong(expected,reason,std::memory_order_acq_rel);
    sit_stop.store(true,std::memory_order_release);
}
bool sit_current_receiver(Memory& m,Address actor,Address& receiver){
    Address table{},controller{},member{},owner{},state{},reference{},sub{},player{};std::uint8_t invalid{};
    auto p=[&](Address at,Address& out){return m.read(at,&out,8)&&out>=0x10000&&out<0x800000000000ULL;};
    if(!p(actor+0x68,table)||!p(table+0x40,controller)||!p(controller+0x130,member)||!p(member,owner)
        ||!p(owner+8,state)||!p(state+0x50,reference)||!p(reference+8,sub)||sub<0x10028
        ||!m.read(sub+0x15,&invalid,1)||invalid)return false;
    receiver=sub-0x28;
    return p(receiver+0x200,player)&&m.read(player+0x15,&invalid,1)&&invalid==0;
}
bool sit_context(Address system,trial::Context& context){
    Memory m;Address world{},receiver{};
    return GetCurrentThreadId()==owned.thread&&trial::current(m,image_base,system,context)
        &&context.objects.actor==owned.actor&&context.objects.manager==owned.manager&&context.objects.system==owned.system
        &&context.fields.actor==sit_owned_handle&&m.read(image_base+0x6d69190,&world,8)&&world==sit_owned_world
        &&sit_current_receiver(m,owned.actor,receiver)&&receiver==sit_receiver;
}
void sit_abort(){
    if(sit_pair)sit_pair->clear();
    const auto reason=sit_stop_reason.load(std::memory_order_acquire);if(reason)sit_note(reason);
    sit_note("sit_handoff_cancelled");sit_phase.store(SitPhase::cancelled,std::memory_order_release);
}
#ifdef SEQUENCE_CURRENT_IDLE_PREPARE
bool sit_capture_installed_pair(native::PreparedSitPair& pair,const char* event_name){
    std::array<native::Request98,2> current{};Address player{};Memory m;
    if(!m.read(sit_receiver+0x200,&player,8))return false;
    for(int channel=0;channel<2;++channel){
        SitMemory memory;native::ClipClockSample sample{};
        if(!native::read_clip_clock(memory,image_base,sit_receiver,player,channel,sample,&current[channel]))return false;
        const auto& request=current[channel];
        if(request.reference70||request.reference80)return false;
        for(auto flag:request.flags40)if(flag)return false;
        try{
            const auto resolved=native::ClipResolver(memory,image_base).resolve(sit_receiver,request,native::TrialClip::SitDown);
            if(resolved.actor!=owned.actor||resolved.world!=sit_owned_world)return false;
        }catch(const native::ResolveFailure&){return false;}
    }
    trial::Context context{};if(!sit_context(owned.system,context))return false;
    for(auto& request:current){
        if(!pair.capture(sit_api,request,sit_receiver,owned.thread)||!seated_capture(request)){
            sit_request_stop("sit_current_template_capture_failed");return false;
        }
        sit_note(event_name,request.channel,request.record_id);
    }
    return pair.ready();
}
#endif
void sit_prepare(){
    Memory m;
    if(!sit_current_receiver(m,owned.actor,sit_receiver)){
        sit_request_stop("sit_prepare_receiver_unavailable");sit_abort();return;
    }
    sit_pair=new native::PreparedSitPair;
#ifdef SEQUENCE_SIT_TO_SEATED
    seated_prepare();
#endif
    sit_deadline.store(GetTickCount64()+10000,std::memory_order_release);
    sit_phase.store(SitPhase::preparing,std::memory_order_release);sit_note("sit_preparing_before_dance");
#ifdef SEQUENCE_CURRENT_IDLE_PREPARE
    sit_capture_installed_pair(*sit_pair,"sit_current_template_captured");
#endif
}
__attribute__((noinline)) std::uint32_t sit_replacement(void* receiver,const native::Request98* request){
#ifdef SEQUENCE_REPEATABLE
    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return sit_original.load()(receiver,request);
#endif
    const auto next=sit_original.load(std::memory_order_acquire);
    if(sit_phase.load(std::memory_order_acquire)!=SitPhase::preparing||!request||!sit_pair
        ||GetCurrentThreadId()!=owned.thread||reinterpret_cast<Address>(receiver)!=sit_receiver
        ||reinterpret_cast<Address>(__builtin_return_address(0))!=image_base+0xa581ee
        ||sit_busy.test_and_set(std::memory_order_acquire))return next(receiver,request);
    SitBusyGuard guard;
    if(sit_stop.load(std::memory_order_acquire))return next(receiver,request);
    if(GetTickCount64()>=sit_deadline.load(std::memory_order_acquire)||!sit_playback_allowed()||sit_direction()){
        sit_request_stop("sit_prepare_expired_or_input");return next(receiver,request);
    }
    if(request->channel<0||request->channel>1||sit_pair->has(request->channel))return next(receiver,request);
    if(++sit_prepare_attempts>256){sit_request_stop("sit_prepare_candidate_limit");return next(receiver,request);}
    if(request->reference70||request->reference80||!request->clip.name_space||!request->clip.resource)return next(receiver,request);
    for(auto flag:request->flags40)if(flag)return next(receiver,request);
    SitMemory memory;native::ClipResolver<SitMemory>::Result resolved{};
    try{resolved=native::ClipResolver(memory,image_base).resolve(reinterpret_cast<Address>(receiver),*request,native::TrialClip::SitDown);}
    catch(const native::ResolveFailure&){return next(receiver,request);}
    trial::Context context{};
    if(!sit_context(owned.system,context)||resolved.actor!=owned.actor||resolved.world!=sit_owned_world){
        sit_request_stop("sit_prepare_context_changed");return next(receiver,request);
    }
    const bool captured=sit_pair->capture(sit_api,*request,sit_receiver,owned.thread);
#ifdef SEQUENCE_SIT_TO_SEATED
    if(captured&&!seated_capture(*request))sit_request_stop("seated_template_capture_failed");
#endif
    const auto result=next(receiver,request); // The original idle request is never replaced here.
    if(result==0xffffffffu)sit_request_stop("sit_prepare_native_idle_rejected");
    else if(captured)sit_note("sit_template_captured",request->channel,result);
    return result;
}
void sit_after_update(Address system){
    const auto phase=sit_phase.load(std::memory_order_acquire);
    if((phase!=SitPhase::preparing&&phase!=SitPhase::playing)||GetCurrentThreadId()!=owned.thread)return;
    if(sit_stop.load(std::memory_order_acquire)){sit_abort();return;}
    if(!sit_playback_allowed()||sit_direction()){
        sit_request_stop("sit_handoff_focus_or_direction");sit_abort();return;
    }
    if(phase==SitPhase::preparing){
        if(GetTickCount64()>=sit_deadline.load(std::memory_order_acquire)){
            sit_request_stop("sit_prepare_timeout");sit_abort();return;
        }
        if(!sit_pair->ready())return;
        if(!gate.direct()){
        trial::Context context{};Memory memory;Address menu_event{};
        if(!sit_context(system,context)||!trial::cached(memory,image_base,trial::selected_definition)
            ||!call_sites()||!menu_return::event_target(memory,image_base,menu_event)){
            sit_request_stop("sit_prepared_context_changed");sit_abort();return;
        }
        sit_deadline.store(GetTickCount64()+30000,std::memory_order_release);
        sit_phase.store(SitPhase::playing,std::memory_order_release);
        TrialRecord record{};record.context=owned;record.context.tick=GetTickCount64();
        record.position=context.fields.position;record.angle=context.fields.angle;
        record.submission=submit_dance(context);
        record.context.stage_key=record.submission.key;record.context.tick=GetTickCount64();
        record.event=record.submission.submit_called?"native_request_returned":"refused_native_key";publish(record);
        if(!record.submission.submit_called||!record.submission.output_matches){
            sit_request_stop("sit_dance_submission_unconfirmed");sit_abort();
        }
        return;
        } // F10 uses the captured idle templates directly, without a native dance.
    }
    if(!gate.direct()){
#ifdef SEQUENCE_CURRENT_IDLE_PREPARE
    if(sit_finish_pending.load(std::memory_order_acquire)){
        // Finalizer completion does not prove that the animation chart has
        // resumed. Require both currently installed idle requests and refresh
        // their source/binding fields after the performance, on this thread.
        auto fresh=std::make_unique<native::PreparedSitPair>();
        if(!sit_capture_installed_pair(*fresh,"sit_post_dance_template_captured")){
            const auto finished_at=sit_finalizer_at.load(std::memory_order_acquire);
            if(finished_at&&GetTickCount64()-finished_at>2000){
                sit_request_stop("sit_post_dance_idle_not_ready");sit_abort();
            }
            return;
        }
        sit_pair->clear();delete sit_pair;sit_pair=fresh.release();
    }
#endif
    if(!sit_finish_pending.exchange(false,std::memory_order_acq_rel)){
        if(finalized.load(std::memory_order_acquire)){sit_request_stop("sit_finalizer_not_eligible");sit_abort();}
        return;
    }
    }
    trial::Context context{};
    if(!sit_context(system,context)){sit_request_stop("sit_immediate_context_changed");sit_abort();return;}
    std::array<native::ClipResolver<SitMemory>::Result,2> resolved{};
    for(int channel=0;channel<2;++channel){
        SitMemory memory;
        try{resolved[channel]=native::ClipResolver(memory,image_base).resolve(sit_receiver,sit_pair->source(channel),native::TrialClip::SitDown);}
        catch(const native::ResolveFailure&){sit_request_stop("sit_immediate_resource_changed");sit_abort();return;}
        if(resolved[channel].actor!=owned.actor||resolved[channel].world!=sit_owned_world){
            sit_request_stop("sit_immediate_actor_changed");sit_abort();return;
        }
    }
    SitLease upper(resolved[0].keep_alive_reference),lower(resolved[1].keep_alive_reference);
    sit_note("sit_immediate_dispatch");
    const auto result=sit_pair->dispatch(sit_api,{resolved[0].clip,resolved[1].clip},sit_receiver,GetCurrentThreadId(),
        [&](Address receiver,const native::Request98& request){return sit_original.load(std::memory_order_acquire)(reinterpret_cast<void*>(receiver),&request);});
    for(unsigned i=0;i<result.calls;++i)sit_note(result.channels[i].status==native::TrialStatus::SubmittedReplacement?"sit_native_accepted":"sit_native_rejected",int(i),result.channels[i].native_result);
    if(result.calls==2&&result.channels[0].status==native::TrialStatus::SubmittedReplacement&&result.channels[1].status==native::TrialStatus::SubmittedReplacement){
#ifdef SEQUENCE_SIT_FEEDBACK
        sit_feedback_begin(sit_receiver,result,resolved);
#ifdef SEQUENCE_SIT_TO_SEATED
        seated_submitted();
#endif
#endif
        sit_note("sit_handoff_complete");sit_phase.store(SitPhase::complete,std::memory_order_release);
    }else {sit_request_stop("sit_immediate_native_refusal");sit_abort();}
}
void sit_poll(){
    const auto phase=sit_phase.load(std::memory_order_acquire);
    if(phase!=SitPhase::preparing&&phase!=SitPhase::playing)return;
    if(GetTickCount64()>=sit_deadline.load(std::memory_order_acquire))sit_request_stop("sit_worker_deadline");
    if(!sit_playback_allowed())sit_request_stop("sit_worker_focus_lost");
    // Reference disposal is deferred to the next matching native update.
}
