#pragma once
#include <cstdint>
#include <utility>
namespace meditation::camera_input {
using Address=std::uintptr_t;
// Bound the actual active camera entity/component, not merely any script with
// the same vtable. Resolve all pointers afresh at the original camera call.
template<class Memory> bool current_script(Memory& m,Address base,Address script){
    Address registry{},manager{},sub{},entity{},array{},component{},value{};std::uint32_t count{};
    auto p=[&](Address at,Address& v){return m.read(at,&v,8)&&v>=0x10000&&v<0x800000000000ULL;};
    if(!p(base+0x6d69180,registry)||!p(registry,manager)||!p(manager,value)||value!=base+0x55ca3b8
        ||!p(manager+0x40,sub)||sub<0x10028)return false;
    entity=sub-0x28;
    if(!p(entity+0x210,array)||!m.read(entity+0x218,&count,4)||count==0||count>24)return false;
    unsigned matches{};
    for(unsigned i=0;i<count;++i){Address candidate{},vt{},owner{},candidate_script{};
        if(!p(array+i*8,candidate)||!p(candidate,vt))return false;
        if(vt!=base+0x560bd58)continue;
        if(!p(candidate+0x10,owner)||owner!=entity||!p(candidate+0x340,candidate_script))return false;
        if(candidate_script==script){component=candidate;++matches;}
    }
    return matches==1&&p(script,value)&&value==base+0x5700218
        &&p(base+0x6d69180,value)&&value==registry&&p(registry,value)&&value==manager
        &&p(manager+0x40,value)&&value==sub&&p(component+0x340,value)&&value==script;
}
// The caller already proved current actor, both seated clips, foreground,
// live game-update heartbeat, original thread, frame deltas and script owner.
// Restore the original flag after one original call; never persist an unlock.
template<class Original> auto forward(bool eligible,std::uint8_t& blocked,Original&& original){
    const bool override=eligible&&blocked==1;
    struct Restore {std::uint8_t& flag;bool changed;~Restore(){if(changed)flag=1;}} restore{blocked,override};
    if(override)blocked=0;
    return std::forward<Original>(original)();
}
}
