from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'src/sequence_full_trial_runtime.cpp'
s=p.read_text(encoding='utf-8')
if 'cycle_callbacks' in s:
    raise SystemExit('One-time migration already applied; edit maintained source directly')
s=s.replace('meditation::sequence_observer::Records<record_limit,TrialRecord> records;', '#ifdef SEQUENCE_REPEATABLE\nmeditation::repeatable::Records<record_limit,TrialRecord> records;\nmeditation::repeatable::Callbacks cycle_callbacks;\n#else\nmeditation::sequence_observer::Records<record_limit,TrialRecord> records;\n#endif')
s=s.replace('struct UpdateGuard{', '#ifdef SEQUENCE_REPEATABLE\n#include "sequence_repeatable.inl"\n#endif\nstruct UpdateGuard{')
s=s.replace('    UpdateGuard guard;', '    UpdateGuard guard;\n#ifdef SEQUENCE_REPEATABLE\n    cycle_after_update(system);\n#endif')
s=s.replace('    if(gate.state()!=trial::Gate::pending)return;', '    if(gate.state()!=trial::Gate::pending)return;\n#ifdef SEQUENCE_REPEATABLE\n    Memory idle_memory;trial::Context idle_context{};\n    if(!trial::current(idle_memory,image_base,system,idle_context)||!cycle_idle(idle_context.objects.actor))return;\n#endif')
for name,params,nextcall in [('start','Address callback,Address b,Address c,Address d','original_start.load()(callback,b,c,d)'),('finish','Address stage,Address b,Address c,Address d','original_exit.load()(stage,b,c,d)'),('cleanup','Address stage,Address b,Address c,Address d','original_cleanup.load()(stage,b,c,d)'),('ui_event','Address recipient,Address b,Address c,Address d','original_ui_event.load()(recipient,b,c,d)')]:
    marker=f'Address {name}({params}){{'
    s=s.replace(marker,marker+'\n#ifdef SEQUENCE_REPEATABLE\n    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return '+nextcall+';\n#endif')
s=s.replace('#ifdef SEQUENCE_NATIVE_STATE\n    if(folder', '#ifdef SEQUENCE_REPEATABLE\n    if(folder!=L"E:\\\\RED MOD\\\\mods\\\\冥想功能\\\\build\\\\sequence-repeatable\\\\")return 2;\n#elif defined(SEQUENCE_NATIVE_STATE)\n    if(folder')
s=s.replace('    for(;;){Sleep(50);flush();gate.expire(GetTickCount64());','''#ifdef SEQUENCE_REPEATABLE
    bool f7_was_down=true;std::uint64_t generation=0;
    event("repeatable_f7_ready");
#endif
    for(;;){Sleep(50);flush();gate.expire(GetTickCount64());
#ifdef SEQUENCE_REPEATABLE
        if(gate.finish_unclaimed())event("cycle_ready_after_unused_command");
        const bool f7_down=(GetAsyncKeyState(VK_F7)&0x8000)!=0;
        const bool press=sit_foreground()&&f7_down&&!f7_was_down;f7_was_down=f7_down;
        if(press)event(gate.arm(++generation,GetTickCount64())?"armed_one_native_attempt":"cycle_busy_ignored_f7",generation);
        if(!submitted_at.load())timeout_reported=false;
#endif''')
s=s.replace('        event(gate.arm(seen,GetTickCount64())?"armed_one_native_attempt":"lifetime_limit_rejected",seen);','''#ifdef SEQUENCE_REPEATABLE
        event(gate.arm(++generation,GetTickCount64())?"armed_one_native_attempt":"cycle_busy_rejected",generation);
#else
        event(gate.arm(seen,GetTickCount64())?"armed_one_native_attempt":"lifetime_limit_rejected",seen);
#endif''')
p.write_text(s,encoding='utf-8')
for filename,marker,call in [('sequence_immediate_sit.inl','std::uint32_t sit_replacement(void* receiver,const native::Request98* request){','sit_original.load()(receiver,request)'),('sequence_native_boundary.inl','Address boundary_advance(Address clock,float a,float b,Address notify,Address output){','boundary_original.load()(clock,a,b,notify,output)')]:
    p=ROOT/'src'/filename;s=p.read_text(encoding='utf-8');s=s.replace(marker,marker+'\n#ifdef SEQUENCE_REPEATABLE\n    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return '+call+';\n#endif');p.write_text(s,encoding='utf-8')
# Same proven idle clock lookup as the independent input trial, with current base.
s=(ROOT/'src/native_input_runtime.cpp').read_text(encoding='utf-8')
idle=s[s.index('bool idle(Address actor){'):s.index('struct Guard{')].replace('bool idle(Address actor){','bool cycle_idle(Address actor){\n    const Address base=image_base;')
(ROOT/'src/sequence_repeatable.inl').write_text(idle+'''
// Reset only after original engine state is idle and all cycle callbacks left.
void cycle_after_update(Address system){
    if(gate.state()!=trial::Gate::claimed)return;
    const auto phase=sit_phase.load();
    if(phase==SitPhase::preparing||phase==SitPhase::playing)return;
    if(phase==SitPhase::complete&&seated_phase!=SeatedPhase::complete&&seated_phase!=SeatedPhase::cancelled)return;
    Memory m;trial::Context current{};
    if(!trial::current(m,image_base,system,current)||!cycle_idle(current.objects.actor))return;
    // Native references must only be released by their original owner thread.
    if(owned.thread&&GetCurrentThreadId()!=owned.thread)return;
    Memory input_memory;meditation::native_input::Context input_context{};
    if(!meditation::native_input::inspect(input_memory,image_base,current.objects.actor,input_context))return;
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
    sit_phase.store(SitPhase::idle);sit_note("cycle_finished_ready_again");owned={};
    cycle_callbacks.open();gate.finish_cycle();
}
''',encoding='utf-8')
print('Repeatable source prepared')
