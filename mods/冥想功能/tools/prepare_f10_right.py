from pathlib import Path
M=Path(__file__).resolve().parents[1];S=M/'src/f10-right-1.7.1'
def edit(n,a,b):
 p=S/n;t=p.read_text('utf8');assert a in t,(n,a);p.write_text(t.replace(a,b),encoding='utf8')
edit('meditation_equipment_session.hpp','sheathed_?i<4:ground_role(i)','sheathed_?(i==2||i==3):ground_role(i)')
edit('meditation_equipment_session.hpp','sheathed_?1.f:0.f','sheathed_&&on_ground(i)?1.f:0.f')
edit('meditation_equipment_session.hpp','api.enabled(model,sheathed_)','api.enabled(model,sheathed_&&on_ground(i))')
edit('meditation_equipment.hpp','''if(bool(s.models[0].record)!=bool(s.models[1].record)
            ||bool(s.models[2].record)!=bool(s.models[3].record)
            ||(!s.models[0].record&&!s.models[2].record))return false;''','''if(bool(s.models[2].record)!=bool(s.models[3].record)
            ||(!s.models[0].record&&!s.models[1].record&&!s.models[2].record))return false;''')
edit('sequence_full_trial_runtime.cpp','release_1_7_0_f10_sheathed_right_loaded_no_hook_yet','release_1_7_1_f10_right_hilt_loaded_no_hook_yet')
for src,dst in [('build_f10_sheathed.py','build_f10_right.py'),('test_f10_equipment_context.py','test_f10_right_context.py')]:
 t=(M/'tools'/src).read_text('utf8').replace('f10-sheathed-1.7.0','f10-right-1.7.1').replace("'version':'1.7.0'","'version':'1.7.1'")
 t=t.replace('tests/f10-sheathed/','tests/f10-right/').replace('test_f10_equipment_context.py','test_f10_right_context.py')
 (M/'tools'/dst).write_text(t,encoding='utf8')
D=M/'tests/f10-right';D.mkdir(exist_ok=True)
(D/'session_fixture.hpp').write_bytes((M/'tests/f10-sheathed/session_fixture.hpp').read_bytes())
t=(M/'tests/f10-sheathed/session_tests.cpp').read_text('utf8')
t=t.replace('world_count==4','world_count==2').replace('local_count==4','local_count==2')
t=t.replace('api.opacity_values[i]==1.f&&api.component_enabled[i]&&(api.masks[i]&2)==0',
 'api.opacity_values[i]==(i>=2?1.f:0.f)&&api.component_enabled[i]==(i>=2)&&(api.masks[i]&2)==(i>=2?0u:2u)')
t=t.replace('check(std::memcmp(&api.pose[i],&s.models[i].original,44)==0);','if(i>=2)check(std::memcmp(&api.pose[i],&s.models[i].original,44)==0);')
t=t.replace('for(int i=0;i<4;++i)','for(int i=2;i<4;++i)')
t=t.replace('four one-time placements','two one-time placements, one-hand sword and scabbard hidden')
t=t.replace('check(api.world_count==2);check(api.writes[4]==0);',
 'check(api.world_count==2);check(!api.frozen[0]&&!api.frozen[1]);check(api.writes[4]==0);')
(D/'session_tests.cpp').write_text(t,encoding='utf8')
(S/'sheathed_layout.hpp').write_text('''#pragma once
#include "meditation_equipment.hpp"
namespace meditation::equipment {
// Reference image: negate 1.7.0 lateral offset, reverse hilt/tip and mirror tilt.
// Offsets are relative to engine heading, never camera/screen coordinates.
inline bool sheathed_layout(const Snapshot& s,std::array<float,3> feet,float heading,
                            std::array<Transform,5>& out){
    for(float f:feet)if(!std::isfinite(f)||std::abs(f)>100000.f)return false;
    if(!std::isfinite(heading))return false;
    const auto& sword=s.models[2];const auto& sheath=s.models[3];
    if(bool(sword.record)!=bool(sheath.record))return false;
    if(!sword.record)return s.models[0].record||s.models[1].record;
    std::array<float,6> b{};
    for(unsigned a=0;a<3;++a){
        b[a]=std::fmin(sword.bounds[a],sheath.bounds[a]);
        b[a+3]=std::fmax(sword.bounds[a+3],sheath.bounds[a+3]);
        if(!std::isfinite(b[a])||!std::isfinite(b[a+3])||b[a]>b[a+3]||b[a+3]-b[a]>10.f)return false;
    }
    if(b[5]-b[2]<.05f)return false;
    const Transform identity{};
    if(std::memcmp(&sword.original,&identity,sizeof(Transform))
        ||std::memcmp(&sheath.original,&identity,sizeof(Transform)))return false;
    constexpr float pi=3.14159265358979323846f,angle=.2617993877991494f;
    const float yaw=heading+pi-angle;
    Transform t{};t.rotation={0,std::sin(yaw/2),0,std::cos(yaw/2)};
    const auto anchor=rotate(t.rotation,{(b[0]+b[3])/2,b[1],(b[2]+b[5])/2});
    // Red-line center is closer than the previous two-sword midpoint.
    constexpr float distance=.75f;
    t.position={feet[0]-distance*std::cos(heading)-anchor[0],feet[1]+.005f-anchor[1],
                feet[2]+distance*std::sin(heading)-anchor[2]};
    for(unsigned axis:{0u,2u}){float cell=std::floor((t.position[axis]+500.f)/1000.f);
        t.tile[axis==0?0:1]=std::int16_t(cell);t.position[axis]-=cell*1000.f;}
    if(!finite(t))return false;
    out[2]=out[3]=t;
    return true;
}
}
''',encoding='utf8')
