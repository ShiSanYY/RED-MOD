// Passive finite observation after the already validated dance -> sit request.
// No new engine hook, playback command, callback, or game-memory write.
bool sit_context(Address,trial::Context&);
std::array<std::optional<native::ClipClockEvidence>,2> sit_clock_evidence;
std::array<std::uint32_t,2> sit_clock_expected_ids{};
std::array<unsigned,2> sit_clock_misses{};
Address sit_feedback_receiver{},sit_feedback_player{};
std::atomic<bool> sit_feedback_active{};
std::uint64_t sit_feedback_deadline{},sit_feedback_next{};
void sit_feedback_note(const char* event_name,int channel,const native::ClipClockSample* sample=nullptr){
    TrialRecord r{};r.context=owned;r.context.stage_key=owned_key.load(std::memory_order_acquire);
    r.context.tick=GetTickCount64();r.context.thread=GetCurrentThreadId();r.context.caller=0;r.event=event_name;
    r.clip_channel=channel;r.native_return_tick=sit_finalizer_at.load(std::memory_order_acquire);
    if(channel>=0){r.expected_clip_id=sit_clock_expected_ids[channel];r.clock_read_misses=sit_clock_misses[channel];}
    if(sample){r.clip_key=sample->key;r.clip_id=sample->id;r.clip_clock=sample->clock;
        r.clip_previous=sample->previous;r.clip_current=sample->current;r.clip_end=sample->end;
        r.clip_wrap=sample->wrap;r.clip_boundary=sample->boundary_flag;}
    publish(r);
}
void sit_feedback_begin(Address receiver,const native::PreparedSitPair::Result& result,
        const std::array<native::ClipResolver<SitMemory>::Result,2>& resolved){
    Memory m;Address player{};
    if(!m.read(receiver+0x200,&player,8)||player<0x10000||player>=0x800000000000ULL){
        sit_feedback_note("sit_feedback_refused_player",-1);return;
    }
    sit_feedback_receiver=receiver;sit_feedback_player=player;
    for(int channel=0;channel<2;++channel){const auto& clip=resolved[channel].clip;
        sit_clock_expected_ids[channel]=result.channels[channel].native_result;
        sit_clock_evidence[channel].emplace(native::ClipClockExpectation{player,Address(clip.name_space),
            Address(clip.resource),result.channels[channel].native_result,clip.name_key,channel,clip.duration});
    }
    sit_feedback_deadline=GetTickCount64()+10000;sit_feedback_next=0;
    sit_feedback_active.store(true,std::memory_order_release);sit_feedback_note("sit_feedback_armed",-1);
}
void sit_feedback_after_update(Address system){
    if(!sit_feedback_active.load(std::memory_order_acquire)||GetCurrentThreadId()!=owned.thread)return;
    auto stop=[&](const char* name){
        sit_feedback_active.store(false,std::memory_order_release);
        for(int i=0;i<2;++i){const auto& e=*sit_clock_evidence[i];
            sit_feedback_note(e.end_seen()?"sit_clock_summary_end_sample":e.started()?"sit_clock_summary_started_only":"sit_clock_summary_not_observed",i);}
        sit_feedback_note(name,-1);
    };
    if(sit_stop.load(std::memory_order_acquire)||!sit_playback_allowed()||sit_direction()){
        stop("sit_feedback_cancelled_input_or_focus");return;
    }
    const auto now=GetTickCount64();
    if(now>=sit_feedback_deadline){stop("sit_feedback_window_finished");return;}
    if(now<sit_feedback_next)return;sit_feedback_next=now+20;
    trial::Context context{};
    if(!sit_context(system,context)){stop("sit_feedback_context_changed");return;}
    unsigned replaced{};
    for(int channel=0;channel<2;++channel){
        SitMemory memory;native::ClipClockSample sample{};
        if(!native::read_clip_clock(memory,image_base,sit_feedback_receiver,sit_feedback_player,channel,sample)){
            ++sit_clock_misses[channel];continue;
        }
        auto& evidence=*sit_clock_evidence[channel];const auto e=evidence.observe(sample);
        const char* name=nullptr;
        switch(e){
        case native::ClipClockEvidence::installed:name="sit_clock_installed";
#ifdef SEQUENCE_SIT_TO_SEATED
            bind_sit_boundary(sample);
#endif
            break;
        case native::ClipClockEvidence::progress:name="sit_clock_progress";break;
        case native::ClipClockEvidence::finite_end_sample:name="sit_clock_finite_end_sample";break;
        case native::ClipClockEvidence::replaced:name="sit_clock_replaced";break;
        default:break;
        }
        if(name)sit_feedback_note(name,channel,&sample);
        replaced+=evidence.replaced_seen();
    }
    if(replaced==2)stop("sit_feedback_replacements_observed");
}
