#include "sequence_equipment_api.hpp"
equipment::Session equipment_session;
bool equipment_failed{},equipment_enabled{};
bool equipment_code(){
    EquipmentMemory memory;Address enable{},disable{};
#ifdef SEQUENCE_EQUIPMENT_V9
    if(!code(0x2d8c080,"48895c24084889742410574883ec30488bf9488db1f4000000c5fa1002c5f82e"))return false;
#endif
    return memory.read(image_base+0x5b4c6c0+0x2e8,&enable,8)&&enable==image_base+0x2d997f0
        &&memory.read(image_base+0x5b4c6c0+0x2f0,&disable,8)&&disable==image_base+0x2d998f0
        &&code(0x466130,"4883ec28f6411a02440fb6027409448841584883c428c30fb64158413ac00f84")
        &&code(0x2d997f0,"40534883ec20488b81c0010000488bd94885c0741b8078150174158088b50000")
        &&code(0x2d998f0,"40534883ec20488b81c0010000488bd94885c0741b8078150174158088b50000")
        &&code(0x26d4b40,"488bc4488958084889681048897018574881ece0000000c5f82970e8c5f82978")
        &&code(0x26d4f60,"e97bfc7e0de065f60f81ff0a06020f8808c8a40065e97bc9e7006d1b0827e902")
        &&code(0xfec4be0,"48895c24084889742410574883ec50c5fc100ac5fb1042208b4228410fb6f1c5")
        &&code(0x26d85e2,"0fb6bba00100004084ff0f94c08883a0010000403ac70f8406010000488b8380")
        &&code(0x26d3870,"49895b08498d53880fb699a2010000498973100fb6b1a001000049897b180fb6")
        &&code(0x26d4054,"0fb69ea0010000488bce4c89b424d8000000440fb6b6a10100004c89bc24e000")
        &&code(0x2c7bf5a,"483bd1750a4084ff750541b201eb034532d2498b81c0010000488b90b8010000")
        &&code(0x2c7be70,"48895c24084889742410574883ec208bda410fb6f9488b5178410fb6f04885d2")
        &&code(0x26d3840,"4c8bdc55415641574881ec90000000488b81800000004c8bf2488be94885c074");
}
bool equipment_context(Address system,trial::Context& context){
    if(gate.state()!=trial::Gate::claimed||sit_phase.load(std::memory_order_acquire)!=SitPhase::complete
        ||seated_phase==SeatedPhase::cancelled
        ||sit_stop.load(std::memory_order_acquire)||sit_direction()||!sit_context(system,context))return false;
#ifdef SEQUENCE_EQUIPMENT_V3
    bool transition=seated_phase==SeatedPhase::await_boundary||seated_phase==SeatedPhase::await_install;
    std::uint64_t boundary{};
    if(gate.direct()&&seated_phase==SeatedPhase::await_install){
        if(equipment::keep_handoff(equipment_session.active(),true,GetTickCount64(),seated_boundary_at))return true;
    }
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
            equipment_failed=true;event("equipment_identity_changed_restored_survivors");
        }
        return;
    }
    if(equipment_failed)return;
    // Start on the first observed native SitDown frame, continuing through the
    // mixed sit/meditation transition without a second wait or placement.
    equipment::Snapshot snapshot{};EquipmentMemory m;
    if(!equipment::read(m,image_base,context.objects.actor,snapshot,gate.direct())){
        equipment_failed=true;event("equipment_snapshot_refused_no_changes");return;
    }
    if(!equipment_session.begin(api,snapshot,context.fields.position,context.fields.angle,gate.direct())){
        char detail[300]{};std::snprintf(detail,sizeof(detail),
            "{\"event\":\"equipment_begin_failure_detail\",\"pid\":%lu,\"tick\":%llu,\"step\":%u,\"model\":%u,\"rollback_complete\":%s}\n",
            GetCurrentProcessId(),GetTickCount64(),unsigned(equipment_session.failure),equipment_session.failure_model,
            equipment_session.rollback_complete?"true":"false");emit(detail);
        equipment_failed=true;event("equipment_layout_refused_restored");return;
    }
    event(gate.direct()?"equipment_sheathed_right_applied":"equipment_tableau_applied");
}
