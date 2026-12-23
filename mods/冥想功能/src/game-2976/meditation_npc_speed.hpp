#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace meditation::npc_speed {
using Address=std::uintptr_t;
#ifndef MEDITATION_NPC_FACTOR
#define MEDITATION_NPC_FACTOR 4
#endif
// Keep the tested V10 research build at 4x; this development build explicitly selects 15x.
inline constexpr float factor=MEDITATION_NPC_FACTOR, radius=100.f;
static_assert(factor==4.f||factor==8.f||factor==15.f);
// Pinned build: native leaf queried by action clocks AND character physics.
inline constexpr Address getter_rva=0x4fffc0;
inline constexpr char getter_prefix[]="488b8188000000440fb64001418d40fd83f80677164c8d0d2400b0ff4898418b";
inline float scale(float original,bool eligible) noexcept {
    // Preserve pauses, native slow motion, hit stops, and invalid states.
    return eligible&&std::isfinite(original)&&original>=.01f&&original<=2.f?original*factor:original;
}
template<class Memory> bool position(Memory& m,Address base,Address actor,std::array<float,3>& out){
    Address table{},component{},vt{};std::array<std::uint8_t,44> raw{};
    if(!m.read(actor+0x68,&table,8)||!m.read(table+0x1a0,&component,8)
        ||!m.read(component,&vt,8)||vt!=base+0x55bf248||!m.read(component+0x98,raw.data(),raw.size()))return false;
    std::array<float,3> local{};std::array<std::int16_t,2> tile{};
    std::memcpy(local.data(),raw.data()+0x1c,12);std::memcpy(tile.data(),raw.data()+0x28,4);
    out={local[0]+1000.f*tile[0],local[1],local[2]+1000.f*tile[1]};
    for(float v:out)if(!std::isfinite(v)||std::abs(v)>100000.f)return false;
    return true;
}
template<class Memory> bool eligible(Memory& m,Address base,Address actor,Address player){
    if(!player||actor==player)return false;
    Address vt{},owner{},meta{},table{},control{},control_owner{};std::uint8_t category{};
    if(!m.read(actor,&vt,8)||vt!=base+0x55857b0 // positively identified normal actor, not player child
        ||!m.read(actor+0xa0,&owner,8)||owner // excludes pets, mounts, playable companions
        ||!m.read(actor+0x88,&meta,8)||!m.read(meta+1,&category,1)
        ||(category!=3&&category!=6) // observed NPCs and unowned wildlife; excludes vehicles/gimmicks
        ||!m.read(actor+0x68,&table,8)||!m.read(table+0x40,&control,8)
        ||!m.read(control,&vt,8)||vt!=base+0x55b5460
        ||!m.read(control+8,&control_owner,8)||control_owner!=actor)return false;
    std::array<float,3> a{},p{};
    if(!position(m,base,actor,a)||!position(m,base,player,p))return false;
    double distance{};for(unsigned i=0;i<3;++i)distance+=double(a[i]-p[i])*double(a[i]-p[i]);
    Address again{};
    return distance<=radius*radius&&m.read(actor+0xa0,&again,8)&&!again
        &&m.read(actor+0x68,&again,8)&&again==table&&m.read(table+0x40,&again,8)&&again==control;
}
}
