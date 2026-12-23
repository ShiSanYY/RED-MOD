#pragma once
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
