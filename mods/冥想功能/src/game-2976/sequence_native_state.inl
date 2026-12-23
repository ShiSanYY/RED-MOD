// The sit clock reports its own finite boundary. Only the established game
// update submits native input; the engine then owns looping and direction exit.
void direct_seated_before_update(Address system,float delta){
    if(!gate.direct()||gate.state()!=trial::Gate::claimed||seated_phase!=SeatedPhase::await_boundary
        ||sit_phase.load()!=SitPhase::complete||GetCurrentThreadId()!=owned.thread
        ||sit_stop.load()||!sit_playback_allowed()||sit_direction())return;
    trial::Context current{};if(!sit_context(system,current))return;
    for(int channel=0;channel<2;++channel){
        auto& watch=boundary_watches[channel];
        if(watch.state.load(std::memory_order_acquire)!=native::BoundaryWatch::watching)return;
        SitMemory memory;native::ClipClockSample sample{};
        if(!native::read_clip_clock(memory,image_base,sit_feedback_receiver,sit_feedback_player,channel,sample)
            ||!native::final_sit_frame(sample,watch.expected,delta))return;
    }
    namespace input=meditation::native_input;
    Memory memory,code_memory;input::Context context{};
    if(!input::code(code_memory,image_base)||!input::inspect(memory,image_base,owned.actor,context))return;
    boundary_active.store(false,std::memory_order_release);
    for(auto& watch:boundary_watches)watch.cancel();
    seated_boundary_at=GetTickCount64();
    seated_phase=SeatedPhase::await_install;seated_deadline=seated_boundary_at+5000;
    input::submit(reinterpret_cast<input::Entry>(image_base+0x1f5bb80),context);
    sit_note("direct_seated_final_frame_input_returned");
}
void seated_cancel(const char* reason){
    if(seated_phase==SeatedPhase::complete||seated_phase==SeatedPhase::cancelled||seated_phase==SeatedPhase::idle)return;
    boundary_active.store(false,std::memory_order_release);for(auto& w:boundary_watches)w.cancel();
    seated_phase=SeatedPhase::cancelled;sit_note(reason);
}
void seated_prepare(){seated_phase=SeatedPhase::capturing;}
// This variant does not retain a second copy of either body request.
bool seated_capture(const native::Request98&){return seated_phase==SeatedPhase::capturing;}
void seated_submitted(){seated_phase=SeatedPhase::await_boundary;seated_deadline=GetTickCount64()+12000;}
void seated_after_update(Address system){
    if(seated_phase==SeatedPhase::idle||seated_phase==SeatedPhase::capturing||seated_phase==SeatedPhase::complete
        ||seated_phase==SeatedPhase::cancelled||GetCurrentThreadId()!=owned.thread)return;
    if(sit_stop.load(std::memory_order_acquire)||!sit_playback_allowed()||sit_direction()){
        seated_cancel("native_state_cancelled_before_entry");return;}
    if(GetTickCount64()>=seated_deadline){seated_cancel("native_state_boundary_or_install_timeout");return;}
    trial::Context context{};
    if(!sit_context(system,context)){seated_cancel("native_state_context_changed");return;}
    if(seated_phase==SeatedPhase::await_boundary){
        for(auto& w:boundary_watches)if(w.state.load(std::memory_order_acquire)!=native::BoundaryWatch::finished)return;
        namespace input=meditation::native_input;
        Memory m,code_memory;input::Context c{};
        if(!input::code(code_memory,image_base)||!input::inspect(m,image_base,owned.actor,c)){
            seated_cancel("native_state_input_contract_changed");return;}
        boundary_active.store(false,std::memory_order_release);
        seated_boundary_at=std::max(boundary_watches[0].returned_at,boundary_watches[1].returned_at);
        // Mark before entry to exclude accidental nested submission.
        seated_phase=SeatedPhase::await_install;
        input::submit(reinterpret_cast<input::Entry>(image_base+0x1f5bb80),c);
        sit_note("native_state_input_returned");seated_deadline=GetTickCount64()+5000;return;
    }
    unsigned installed{};
    for(int channel=0;channel<2;++channel){SitMemory m;native::ClipClockSample sample{};
        if(native::read_clip_clock(m,image_base,sit_feedback_receiver,sit_feedback_player,channel,sample)
            &&sample.key==0x5423917c){++installed;}
    }
    if(installed==2){seated_phase=SeatedPhase::complete;sit_note("native_state_seated_both_channels_observed");}
}
