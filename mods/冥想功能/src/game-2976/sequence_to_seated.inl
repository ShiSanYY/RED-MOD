// One finite seated clip after sit. Continuous looping and direction get-up
// are deliberately not claimed by this intermediate native integration trial.
std::array<native::ClipClockExpectation,2> seated_expected;
unsigned seated_installed{};
void seated_cancel(const char* reason){
    if(seated_phase==SeatedPhase::complete||seated_phase==SeatedPhase::cancelled||seated_phase==SeatedPhase::idle)return;
    boundary_active.store(false,std::memory_order_release);for(auto& watch:boundary_watches)watch.cancel();
    if(seated_pair)seated_pair->clear();seated_phase=SeatedPhase::cancelled;sit_note(reason);sit_note("seated_handoff_cancelled");
}
void seated_prepare(){seated_pair=new native::PreparedSitPair;seated_phase=SeatedPhase::capturing;}
bool seated_capture(const native::Request98& request){return seated_pair&&seated_pair->capture(sit_api,request,sit_receiver,owned.thread);}
void seated_submitted(){seated_phase=SeatedPhase::await_boundary;seated_deadline=GetTickCount64()+12000;}
void seated_after_update(Address system){
    if(seated_phase==SeatedPhase::idle||seated_phase==SeatedPhase::complete||seated_phase==SeatedPhase::cancelled||GetCurrentThreadId()!=owned.thread)return;
    if(sit_stop.load(std::memory_order_acquire)||!sit_playback_allowed()||sit_direction()){
        seated_cancel("seated_handoff_stopped_before_dispatch");return;
    }
    if(seated_phase==SeatedPhase::capturing)return;
    if(GetTickCount64()>=seated_deadline){seated_cancel("seated_handoff_no_confirmed_boundary_or_install");return;}
    if(seated_phase==SeatedPhase::await_boundary){
        for(const auto& w:boundary_watches)if(w.state.load(std::memory_order_acquire)!=native::BoundaryWatch::finished)return;
        trial::Context context{};
        if(!sit_context(system,context)){seated_cancel("seated_handoff_context_changed");return;}
        boundary_active.store(false,std::memory_order_release);
        std::array<native::ClipResolver<SitMemory>::Result,2> resolved{};
        for(int i=0;i<2;++i){SitMemory memory;
            try{resolved[i]=native::ClipResolver(memory,image_base).resolve(sit_receiver,seated_pair->source(i),native::TrialClip::Seated);}
            catch(const native::ResolveFailure&){seated_cancel("seated_handoff_resource_changed");return;}
            if(resolved[i].actor!=owned.actor||resolved[i].world!=sit_owned_world){seated_cancel("seated_handoff_actor_changed");return;}
        }
        SitLease upper(resolved[0].keep_alive_reference),lower(resolved[1].keep_alive_reference);
        seated_boundary_at=std::max(boundary_watches[0].returned_at,boundary_watches[1].returned_at);
        const auto result=seated_pair->dispatch(sit_api,{resolved[0].clip,resolved[1].clip},sit_receiver,GetCurrentThreadId(),
            [&](Address receiver,const native::Request98& request){return sit_original.load(std::memory_order_acquire)(reinterpret_cast<void*>(receiver),&request);});
        for(unsigned i=0;i<result.calls;++i){native::ClipClockSample sample{};sample.channel=int(i);sample.key=resolved[i].clip.name_key;sample.id=result.channels[i].native_result;sample.end=resolved[i].clip.duration;
            boundary_note(result.channels[i].status==native::TrialStatus::SubmittedReplacement?"seated_native_accepted":"seated_native_rejected",int(i),sample,seated_boundary_at);
            seated_expected[i]={sit_feedback_player,Address(resolved[i].clip.name_space),Address(resolved[i].clip.resource),sample.id,sample.key,int(i),sample.end};
        }
        if(result.calls!=2||result.channels[0].status!=native::TrialStatus::SubmittedReplacement||result.channels[1].status!=native::TrialStatus::SubmittedReplacement){
            seated_cancel("seated_handoff_native_refusal");return;
        }
        seated_phase=SeatedPhase::await_install;seated_deadline=GetTickCount64()+5000;return;
    }
    trial::Context context{};
    if(!sit_context(system,context)){seated_cancel("seated_install_context_changed");return;}
    for(int i=0;i<2;++i){
        if(seated_installed&(1u<<i))continue;
        SitMemory memory;native::ClipClockSample sample{};
        if(native::read_clip_clock(memory,image_base,sit_receiver,sit_feedback_player,i,sample)&&native::matches_clock(sample,seated_expected[i])){
            seated_installed|=1u<<i;boundary_note("seated_clock_installed",i,sample,seated_boundary_at);
        }
    }
    if(seated_installed==3){seated_phase=SeatedPhase::complete;sit_note("seated_handoff_complete");}
}
