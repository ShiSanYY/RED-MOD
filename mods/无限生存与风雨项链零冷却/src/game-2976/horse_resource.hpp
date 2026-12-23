#pragma once
#include "controlled_actor.hpp"
#include "resource_policy.hpp"
#include <array>
#include <cstring>
#include <string_view>

namespace survival::live {
// A cold registry walk can exceed the player's 4 KiB budget. Give only this
// bounded horse lookup its own budget; never relax the existing player reader.
struct HorseMemory {
    std::size_t used{};
    bool read(A at,void* out,std::size_t n){
        if(!n||n>512||used+n>128*1024)return false;
        used+=n;Memory part;return part.read(at,out,n);
    }
};
// 2944 native identity evidence: research/horse-stamina/SERVER-AND-MODULES-4860.json.
// The registry is a pointer array, NOT an ID-indexed array. Cache its verified
// slot only; every reuse checks the current world, player, parent ID and owner.
struct HorseCache {A manager{},array{},slot{},actor{};std::uint32_t id{};};
struct Horse {Player player;A manager{},array{},slot{},hierarchy{},actor{},table{},status{};
    std::uint32_t id{},capacity{};};
inline bool same_pointer(auto& m,A at,A expected){A p{};return read(m,at,p)&&p==expected;}
inline bool mounted_still(auto& m,A base,const Horse& h){
    A world{};std::uint32_t id{},count{};
    return still_current(m,base,h.player)&&ptr(m,base+0x6d69190,world)
      &&same_pointer(m,world+0x30,h.manager)&&same_pointer(m,h.manager+0x128,h.array)
      &&read(m,h.manager+0x134,count)&&count==h.capacity
      &&same_pointer(m,h.player.table+55*8,h.hierarchy)&&type(m,h.hierarchy,base,0x5578bb8)
      &&same_pointer(m,h.hierarchy+8,h.player.actor)&&read(m,h.hierarchy+0x1c,id)&&id==h.id
      &&same_pointer(m,h.slot,h.actor)&&type(m,h.actor,base,0x5585c40)
      &&read(m,h.actor+0x60,id)&&id==h.id&&same_pointer(m,h.actor+0x68,h.table)
      &&same_pointer(m,h.table+0x20,h.status)&&type(m,h.status,base,0x558d868)
      &&same_pointer(m,h.status+8,h.actor)
      &&read(m,h.hierarchy+0x1c,id)&&id==h.id;
}
inline bool mounted(auto& m,A base,HorseCache& cache,Horse& out,unsigned& reason,bool allow_scan=true){
    out={};Horse h;A world{};reason=1;
    if(!current(m,base,h.player)||!ptr(m,base+0x6d69190,world)||!ptr(m,world+0x30,h.manager)
      ||!ptr(m,h.player.table+55*8,h.hierarchy)||!type(m,h.hierarchy,base,0x5578bb8)
      ||!same_pointer(m,h.hierarchy+8,h.player.actor)||!read(m,h.hierarchy+0x1c,h.id))return false;
    reason=2;if((h.id&0xf0000000u)!=0xb0000000u){cache={};return false;}
    reason=3;
    if(!ptr(m,h.manager+0x128,h.array)||!read(m,h.manager+0x134,h.capacity)||!h.capacity||h.capacity>4096)return false;
    auto candidate=[&](A slot,A& actor){std::uint32_t id{};
        return ptr(m,slot,actor)&&type(m,actor,base,0x5585c40)&&read(m,actor+0x60,id)&&id==h.id;};
    if(cache.manager==h.manager&&cache.array==h.array&&cache.id==h.id&&cache.slot>=h.array
      &&(cache.slot-h.array)%8==0&&(cache.slot-h.array)/8<h.capacity
      &&candidate(cache.slot,h.actor)&&h.actor==cache.actor)h.slot=cache.slot;
    else {
        cache={};h.actor=0;
        if(!allow_scan){reason=4;return false;}
        for(unsigned i=0;i<h.capacity;++i){A actor{};
            if(candidate(h.array+i*8,actor)){h.actor=actor;h.slot=h.array+i*8;break;}}
        if(!h.slot){reason=4;return false;}
    }
    reason=5;A control{},holder{},str{},chars{};std::array<char,160> path{};
    if(!ptr(m,h.actor+0x68,h.table)||!ptr(m,h.table+0x20,h.status)||!type(m,h.status,base,0x558d868)
      ||!same_pointer(m,h.status+8,h.actor)||!ptr(m,h.table+0x40,control)||!type(m,control,base,0x55b5460)
      ||!same_pointer(m,control+8,h.actor)||!ptr(m,control+0x40,holder)||!ptr(m,holder+0x38,str)
      ||!ptr(m,str,chars)||!read(m,chars,path)||!std::memchr(path.data(),0,path.size())
      ||!std::string_view(path.data()).starts_with("character/appearance/4_riding/cd_r0002_00_horse/"))return false;
    reason=6;if(!mounted_still(m,base,h))return false;
    cache={h.manager,h.array,h.slot,h.actor,h.id};out=h;reason=0;return true;
}
inline bool horse_root(auto& m,A base,const Horse& h,A wanted,ResourceRoot& out){
    out={};A root{},status{},actor{},table{},entries{};std::uint32_t id{},count{};
    if(!mounted_still(m,base,h)||!ptr(m,h.status+0x18,root))return false;
    if(wanted)root=wanted;
    if(!ptr(m,root,status)||!ptr(m,status+8,actor)||!read(m,actor+0x60,id)||id!=h.id)return false;
    const bool client=actor==h.actor;
    if(!type(m,actor,base,client?0x5585c40:0x5b1e2b0)
      ||!type(m,status,base,client?0x558d868:0x5b203f0)
      ||!ptr(m,actor+0x68,table)||!same_pointer(m,table+0x20,status)
      ||!same_pointer(m,status+0x18,root)||!ptr(m,root+0x58,entries)
      ||!read(m,root+0x60,count)||!count||count>64)return false;
    std::uint32_t fresh_count{},fresh_id{};
    if(!same_pointer(m,root,status)||!same_pointer(m,status+8,actor)||!same_pointer(m,actor+0x68,table)
      ||!same_pointer(m,table+0x20,status)||!same_pointer(m,status+0x18,root)
      ||!same_pointer(m,root+0x58,entries)||!read(m,root+0x60,fresh_count)||fresh_count!=count
      ||!read(m,actor+0x60,fresh_id)||fresh_id!=id||!mounted_still(m,base,h))return false;
    out={h.actor,root,entries,count};return true;
}
inline bool horse_value(auto& m,A base,const Horse& h,A root,A entry,std::int64_t& value){
    ResourceRoot r;if(!horse_root(m,base,h,root,r)||entry<r.entries
      ||(entry-r.entries)%0x90||(entry-r.entries)/0x90>=r.count)return false;
    Resource s;
    if(!read(m,entry,s.type)||s.type!=22||!read(m,entry+8,s.current)||!read(m,entry+0x18,s.maximum)
      ||!read(m,entry+0x20,s.extra)||!read(m,entry+0x28,s.minimum))return false;
    ResourceRoot fresh;
    if(!horse_root(m,base,h,root,fresh)||fresh.entries!=r.entries||fresh.count!=r.count)return false;
    return replacement({r.actor,r.root,r.entries,true,r.count},h.actor,entry,s,{false,true,false},value);
}
}
