#pragma once
#include "meditation_day_clock.hpp"
namespace meditation::campfire {
// Read the same validated calendar as accepted meditation acceleration. This
// does not advance time or call any native API. Normal field only; uncertainty
// defers cleanup instead of substituting wall-clock time.
template<class Memory> bool calendar(Memory& memory,std::uintptr_t base,std::uint64_t& visible_ms){
    using A=std::uintptr_t;A holder{},manager{},user{},actor{},vt{};
    if(!memory.read(base+0x6d694f8,&holder,8)||!holder||!memory.read(holder+8,&manager,8)||!manager||
       !memory.read(manager+0x58,&user,8)||!user||!memory.read(user,&vt,8)||vt!=base+0x55b59f0||
       !memory.read(user+0xd8,&actor,8)||!actor||!memory.read(actor,&vt,8)||vt!=base+0x5585c40)return false;
    day_clock::Sample sample{};
    if(!day_clock::read(memory,base,actor,sample))return false;
    visible_ms=day_clock::visible(sample.internal_ms);return true;
}
}
