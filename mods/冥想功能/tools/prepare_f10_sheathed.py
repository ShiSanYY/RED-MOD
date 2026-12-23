"""Apply the reviewed F10-only changes to the new unsealed 1.7.0 source."""
from pathlib import Path
M=Path(__file__).resolve().parents[1];S=M/'src/f10-sheathed-1.7.0'
def edit(name,old,new):
 p=S/name;t=p.read_text('utf8');assert old in t,(name,old);p.write_text(t.replace(old,new),encoding='utf8')
edit('meditation_equipment.hpp','Snapshot& out){','Snapshot& out,bool sheathed=false){')
edit('meditation_equipment.hpp','if(index==names.size())continue;','if(index==names.size()||(sheathed&&index==4))continue;')
edit('meditation_equipment.hpp','if(!s.models[0].record||!s.models[2].record)return false;', '''if(sheathed){
        if(bool(s.models[0].record)!=bool(s.models[1].record)
            ||bool(s.models[2].record)!=bool(s.models[3].record)
            ||(!s.models[0].record&&!s.models[2].record))return false;
    }else if(!s.models[0].record||!s.models[2].record)return false;''')
edit('meditation_equipment_session.hpp','#include "meditation_equipment.hpp"','#include "sheathed_layout.hpp"')
edit('meditation_equipment_session.hpp','bool active_{};','''bool active_{};
    bool sheathed_{};
    bool on_ground(unsigned i)const{return sheathed_?i<4:ground_role(i);}
    bool managed_visibility(unsigned i)const{return sheathed_||!ground_role(i);}''')
edit('meditation_equipment_session.hpp','!ground_role(i)','!on_ground(i)')
# managed_visibility must include ALL F10 moved models so their original fade
# and enable flags are restored even if the native animation changed them.
edit('meditation_equipment_session.hpp','if(!on_ground(i)&&!api.opacity(model,model.opacity))','if(managed_visibility(i)&&!api.opacity(model,model.opacity))')
edit('meditation_equipment_session.hpp','if(!on_ground(i)&&!api.enabled(model,model.enabled!=0))','if(managed_visibility(i)&&!api.enabled(model,model.enabled!=0))')
edit('meditation_equipment_session.hpp','if(!on_ground(i)&&!api.opacity(model,0.f))','if(managed_visibility(i)&&!api.opacity(model,sheathed_?1.f:0.f))')
edit('meditation_equipment_session.hpp','if(!on_ground(i)&&!api.enabled(model,false))','if(managed_visibility(i)&&!api.enabled(model,sheathed_))')
edit('meditation_equipment_session.hpp','feet,float heading){','feet,float heading,bool sheathed=false){')
edit('meditation_equipment_session.hpp','std::array<Transform,5> targets{};if(!layout(s,feet,heading,targets))',
 '''std::array<Transform,5> targets{};if(sheathed?s.models[4].record!=0||!sheathed_layout(s,feet,heading,targets):!layout(s,feet,heading,targets))''')
edit('meditation_equipment_session.hpp','snapshot_=s;targets_=targets;active_=true;','snapshot_=s;targets_=targets;active_=true;sheathed_=sheathed;')
edit('meditation_equipment_session.hpp','if(ground_role(i)){','if(on_ground(i)){')
edit('sequence_equipment.inl','    if(gate.direct())return false;\n','')
edit('sequence_equipment.inl','    if(transition){','''    if(gate.direct()&&seated_phase==SeatedPhase::await_install){
        if(equipment::keep_handoff(equipment_session.active(),true,GetTickCount64(),seated_boundary_at))return true;
    }
    if(transition){''')
edit('sequence_equipment.inl','context.objects.actor,snapshot))','context.objects.actor,snapshot,gate.direct()))')
edit('sequence_equipment.inl','context.fields.position,context.fields.angle))','context.fields.position,context.fields.angle,gate.direct()))')
edit('sequence_equipment.inl','event("equipment_tableau_applied");','event(gate.direct()?"equipment_sheathed_right_applied":"equipment_tableau_applied");')
edit('sequence_native_state.inl','seated_phase=SeatedPhase::await_install;seated_deadline=GetTickCount64()+5000;',
 'seated_boundary_at=GetTickCount64();\n    seated_phase=SeatedPhase::await_install;seated_deadline=seated_boundary_at+5000;')
edit('sequence_full_trial_runtime.cpp','release_1_6_0_f10_direct_sit_loaded_no_hook_yet','release_1_7_0_f10_sheathed_right_loaded_no_hook_yet')
p=M/'tools/build_f10_sheathed.py';t=p.read_text('utf8').replace('f10-smooth-1.6.3','f10-sheathed-1.7.0').replace("'version':'1.6.3'","'version':'1.7.0'")
t=t.replace("test('smooth_window'", "test('sheathed_layout',[MOD/'tests/f10-sheathed/layout_tests.cpp'])\ntest('sheathed_session',[MOD/'tests/f10-sheathed/session_tests.cpp'])\ntest('smooth_window'")
p.write_text(t,encoding='utf8')
print('Prepared F10 sheathed source and build entry')
