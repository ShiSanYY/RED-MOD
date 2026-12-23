bool cycle_idle(Address actor){
    const Address base=image_base;
    Memory m;Address table{},controller{},member{},owner{},state{},ref{},sub{},player{},v{};
    auto p=[&](Address at,Address& value){return m.read(at,&value,8)&&value>=0x10000&&value<0x800000000000ULL;};
    if(!p(actor+0x68,table)||!p(table+0x40,controller)||!p(controller+0x130,member)||!p(member,owner)
        ||!p(owner+8,state)||!p(state+0x50,ref)||!p(ref+8,sub)||sub<0x10028||!p(sub-0x28+0x200,player))return false;
    std::uint8_t inactive{};if(!m.read(sub+0x15,&inactive,1)||inactive)return false;
    constexpr std::string_view names[]={
        "character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_std_idle_00.paa",
        "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_stt_00.paa",
        "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_00.paa",
        "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_01.paa"};
    for(int channel=0;channel<2;++channel){Memory clock_memory;native::ClipClockSample sample{};
        if(!native::read_clip_clock(clock_memory,base,sub-0x28,player,channel,sample))return false;
        bool known=false;for(auto name:names)known|=sample.key==native::name_hash(name);if(!known)return false;
    }
    return p(actor+0x68,v)&&v==table&&p(table+0x40,v)&&v==controller&&p(ref+8,v)&&v==sub;
}

// Reset only after original engine state is idle and all cycle callbacks left.
void cycle_after_update(Address system){
    if(gate.state()!=trial::Gate::claimed)return;
    // Submission can precede native stage start by several frames. Do not recycle it early.
    if(!gate.can_reset(owned_key.load(std::memory_order_acquire),finalized.load(std::memory_order_acquire)))return;
    const auto phase=sit_phase.load();
    if(phase==SitPhase::preparing||phase==SitPhase::playing)return;
    if(phase==SitPhase::complete&&seated_phase!=SeatedPhase::complete&&seated_phase!=SeatedPhase::cancelled)return;
    Memory m;trial::Context current{};
    if(!trial::current(m,image_base,system,current)||!cycle_idle(current.objects.actor))return;
    // Native references must only be released by their original owner thread.
    if(owned.thread&&GetCurrentThreadId()!=owned.thread)return;
    Memory input_memory;meditation::native_input::Context input_context{};
    // The input/equipment state belongs to the F11 sit handoff. F12 never enters
    // it; its accepted completion contract is finalizer + fresh idle queues/clips.
    if(!gate.action()&&!meditation::native_input::inspect(input_memory,image_base,current.objects.actor,input_context))return;
    if(!cycle_callbacks.close())return;
    owned_key.store(0);boundary_active.store(false);sit_feedback_active.store(false);
    if(sit_pair){sit_pair->clear();delete sit_pair;sit_pair=nullptr;}
    for(auto& watch:boundary_watches){watch.state.store(native::BoundaryWatch::unused);watch.expected={};watch.installed={};watch.returned_at=0;}
    for(auto& evidence:sit_clock_evidence)evidence.reset();
    sit_clock_expected_ids={};sit_clock_misses={};sit_feedback_receiver=sit_feedback_player=0;
    sit_feedback_deadline=sit_feedback_next=0;
    sit_receiver=0;sit_prepare_attempts=0;sit_deadline.store(0);sit_stop_reason.store(nullptr);
    sit_stop.store(false);sit_finish_pending.store(false);sit_finalizer_at.store(0);
    sit_owned_world=0;sit_owned_handle=0;seated_phase=SeatedPhase::idle;seated_deadline=seated_boundary_at=0;
    started.store(false);exit_seen.store(false);finalized.store(false);submitted_at.store(0);
    cleanup_recorded.store(false);forwarded_menu_recorded.store(false);menu_was_suppressed.store(false);cleanup_completed.store(false);
    sit_phase.store(SitPhase::idle);
    TrialRecord done{};done.context=owned;done.context.serial=cycle_serial;done.context.tick=GetTickCount64();
    done.context.thread=GetCurrentThreadId();done.event="cycle_finished_ready_again";publish(done);owned={};
    cycle_callbacks.open();gate.finish_cycle();
}
