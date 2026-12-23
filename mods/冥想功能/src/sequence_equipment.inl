#include "sequence_equipment_api.hpp"
#ifdef SEQUENCE_LANTERN
#include "sequence_lantern.inl"
#endif
equipment::Session equipment_session;
bool equipment_failed{},equipment_enabled{};
bool equipment_code(){
    EquipmentMemory memory;Address enable{},disable{};
#ifdef SEQUENCE_EQUIPMENT_V9
    if(!code(0x2cb9220,"48895c24084889742410574883ec30488bf9488db1f4000000c5fa1002c5f82e"))return false;
#endif
    return memory.read(image_base+0x5a30c48+0x2e8,&enable,8)&&enable==image_base+0x2cc69f0
        &&memory.read(image_base+0x5a30c48+0x2f0,&disable,8)&&disable==image_base+0x2cc6af0
        &&code(0x3f6360,"4883ec28f6411a02440fb6027409448841584883c428c30fb64158413ac00f84")
        &&code(0x2cc69f0,"40534883ec20488b81c0010000488bd94885c0741b8078150174158088b50000")
        &&code(0x2cc6af0,"40534883ec20488b81c0010000488bd94885c0741b8078150174158088b50000")
        &&code(0x2619990,"488bc4488958084889681048897018574881ece0000000c5f82970e8c5f82978")
        &&code(0x2619db0,"e98b8d450da4bde937105702bcf16cc1da0f83e211b5010f8237a22301b3a60c")
        &&code(0xfa72b40,"48895c24084889742410574883ec50c5fc100ac5fb1042208b4228410fb6f1c5")
        &&code(0x261d432,"0fb6bba00100004084ff0f94c08883a0010000403ac70f8406010000488b8380")
        &&code(0x26186c0,"49895b08498d53880fb699a2010000498973100fb6b1a001000049897b180fb6")
        &&code(0x2618ea4,"0fb69ea0010000488bce4c89b424d8000000440fb6b6a10100004c89bc24e000")
        &&code(0x2bab96a,"483bd1750a4084ff750541b201eb034532d2498b81c0010000488b90c0010000")
        &&code(0x2bab880,"48895c24084889742410574883ec208bda410fb6f9488b5178410fb6f04885d2")
        &&code(0x2618690,"4c8bdc55415641574881ec90000000488b81800000004c8bf2488be94885c074");
}
bool equipment_context(Address system,trial::Context& context){
    if(gate.state()!=trial::Gate::claimed||sit_phase.load(std::memory_order_acquire)!=SitPhase::complete
        ||seated_phase==SeatedPhase::cancelled
        ||sit_stop.load(std::memory_order_acquire)||sit_direction()||!sit_context(system,context))return false;
#ifdef SEQUENCE_EQUIPMENT_V3
    bool transition=seated_phase==SeatedPhase::await_boundary||seated_phase==SeatedPhase::await_install;
    std::uint64_t boundary{};
    if(transition){
        for(const auto& watch:boundary_watches){
            if(watch.state.load(std::memory_order_acquire)!=native::BoundaryWatch::finished){transition=false;break;}
            boundary=std::max(boundary,watch.returned_at);
        }
    }
    if(equipment::keep_handoff(equipment_session.active(),transition,GetTickCount64(),boundary))return true;
#endif
    std::array<std::uint32_t,2> keys{};
    for(int channel=0;channel<2;++channel){SitMemory m;native::ClipClockSample sample{};
        if(!native::read_clip_clock(m,image_base,sit_feedback_receiver,sit_feedback_player,channel,sample))return false;
        keys[channel]=sample.key;}
    return equipment::active_pose(keys[0],keys[1]);
}
void equipment_restore(){
#ifdef SEQUENCE_LANTERN
    lantern_finish();
#endif
    if(!equipment_session.active())return;
    EquipmentApi api;event(equipment_session.restore(api)?"equipment_restored":"equipment_restore_skipped_replaced_object");
}
void equipment_before_update(Address system){
    if(!equipment_enabled||!equipment_session.active()||GetCurrentThreadId()!=owned.thread)return;
    trial::Context context{};
    // Direction and state changes restore before the native tick can apply the
    // next standing/drawn-weapon visibility, preserving native ownership order.
    if(!equipment_context(system,context))equipment_restore();
}
void equipment_after_update(Address system){
    if(!equipment_enabled||GetCurrentThreadId()!=owned.thread)return;
    trial::Context context{};EquipmentApi api;
    if(!equipment_context(system,context)){
        equipment_restore();equipment_failed=false;return;
    }
    if(equipment_session.active()){
        if(!equipment_session.hold(api)){
#ifdef SEQUENCE_LANTERN
            lantern_finish();
#endif
            equipment_failed=true;event("equipment_identity_changed_restored_survivors");
        }
#ifdef SEQUENCE_LANTERN
        else lantern_hold();
#endif
        return;
    }
    if(equipment_failed)return;
    // Start on the first observed native SitDown frame, continuing through the
    // mixed sit/meditation transition without a second wait or placement.
    equipment::Snapshot snapshot{};EquipmentMemory m;
    if(!equipment::read(m,image_base,context.objects.actor,snapshot)){
        equipment_failed=true;event("equipment_snapshot_refused_no_changes");return;
    }
    if(!equipment_session.begin(api,snapshot,context.fields.position,context.fields.angle)){
        char detail[300]{};std::snprintf(detail,sizeof(detail),
            "{\"event\":\"equipment_begin_failure_detail\",\"pid\":%lu,\"tick\":%llu,\"step\":%u,\"model\":%u,\"rollback_complete\":%s}\n",
            GetCurrentProcessId(),GetTickCount64(),unsigned(equipment_session.failure),equipment_session.failure_model,
            equipment_session.rollback_complete?"true":"false");emit(detail);
        equipment_failed=true;event("equipment_layout_refused_restored");return;
    }
    event("equipment_tableau_applied");
#ifdef SEQUENCE_LANTERN
    lantern_begin(snapshot,equipment_session.target(5));
#endif
}
