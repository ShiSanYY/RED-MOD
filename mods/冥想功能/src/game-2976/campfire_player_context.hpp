#pragma once
#include "campfire_prepare.hpp"
#include <cmath>
namespace meditation::campfire {
inline constexpr float forward_distance=1.0f;
struct PlayerContext {std::uintptr_t actor{},field{};prepare::Transform placement;};
template<class Read> bool player_context(Read read,std::uintptr_t base,PlayerContext& out){
    using A=std::uintptr_t;
    auto ptr=[&](A at){A v{};return read(at,&v,8)?v:A{};};
    auto type=[&](A object,A vt){return object && ptr(object)==base+vt;};
    const A client_manager=ptr(ptr(base+0x6d694f8)+8);
    const A user=ptr(client_manager+0x58);
    if(!type(user,0x55b59f0))return false;
    std::uint32_t entity{};if(!read(user+0x60,&entity,4))return false;
    const A manager=ptr(ptr(base+0x6d69500)+8);
    if(!type(manager,0x5b25988))return false;
    std::uint32_t buckets{},used{};
    if(!read(manager+0x98,&buckets,4)||!read(manager+0x9c,&used,4)||!buckets||buckets>100000||!used)return false;
    const A table=ptr(manager+0xa8),values=ptr(manager+0xb0);
    const auto key=entity&0xfffffu;
    const A bucket=table+(key%buckets)*0x100;
    std::uint32_t count{};if(!table||!values||!read(bucket,&count,4)||count>31)return false;
    A server_user{};
    for(std::uint32_t i=0;i<count;++i){
        std::uint32_t entry[2]{};if(!read(bucket+8+i*8,entry,8))return false;
        if(entry[0]!=key)continue;
        if(entry[1]>100000)return false;
        const A node=ptr(values+entry[1]*8);
        std::uint32_t confirmed{};
        if(!read(node+4,&confirmed,4)||confirmed!=key||server_user)return false;
        server_user=ptr(node+8);
    }
    if(!type(server_user,0x5b257a8))return false;
    std::uint32_t server_entity{};
    if(!read(server_user+0x60,&server_entity,4)||server_entity!=entity)return false;
    const A actor=ptr(server_user+0xd0);
    if(!type(actor,0x5b1e2b0))return false;
    const A tf=ptr(ptr(actor+0x68)+0x1a0);
    // 2944 ServerTransformSync embeds FieldContext at +4f0 (2850: +4d8).
    // Constructor and native actor field accessor pin its +10 field/+50 sector.
    const A field=ptr(tf+0x500),sector=ptr(tf+0x540);
    if(!type(field,0x5b29a60)||!type(sector,0x5b29a50))return false;
    const A start=ptr(field+0x250);
    std::uint32_t sectors{};if(!read(field+0x258,&sectors,4)||!sectors||sectors>1000000)return false;
    if(sector<start||sector-start>=std::uint64_t(sectors)*0x78||(sector-start)%0x78)return false;
    std::array<std::byte,44> raw{},again{};
    if(!read(tf+0x98,raw.data(),44))return false;
    prepare::Transform transform{};std::memcpy(&transform,raw.data(),40);
    std::int16_t tiles[2]{};std::memcpy(tiles,raw.data()+40,4);
    float qx=transform.rotation[0],qy=transform.rotation[1],qz=transform.rotation[2],qw=transform.rotation[3];
    const float norm=qx*qx+qy*qy+qz*qz+qw*qw;
    if(!std::isfinite(norm)||norm<0.9f||norm>1.1f)return false;
    // Kliff faces local -Z, as verified by the accepted equipment tableau.
    const float fx=-2.f*(qx*qz+qy*qw),fz=-(1.f-2.f*(qx*qx+qy*qy));
    const float length=std::sqrt(fx*fx+fz*fz);
    if(!std::isfinite(length)||length<0.5f)return false;
    prepare::Transform placement{};
    placement.position[0]=transform.position[0]+1000.f*tiles[0]+forward_distance*fx/length;
    placement.position[1]=transform.position[1];
    placement.position[2]=transform.position[2]+1000.f*tiles[1]+forward_distance*fz/length;
    for(float v:placement.position)if(!std::isfinite(v)||std::abs(v)>1000000.f)return false;
    if(!read(tf+0x98,again.data(),44)||raw!=again||ptr(tf+0x500)!=field||
       ptr(manager+0xa8)!=table||ptr(manager+0xb0)!=values)return false;
    out={actor,field,placement};return true;
}
}
