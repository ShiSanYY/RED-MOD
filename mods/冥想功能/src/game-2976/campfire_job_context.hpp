#pragma once
#include <cstdint>
namespace meditation::campfire {
// 26b25e0 retains the actor attachment until after 26b29d0 returns. Its
// context[0] is also the actor used by native equipment-spawn handler 28fe450.
template<class Read> std::uintptr_t job_actor(Read read,std::uintptr_t base,
    std::uintptr_t caller,std::uintptr_t context,unsigned char server_context){
    using A=std::uintptr_t;A actor{},vt{};std::uint16_t state{};
    if(caller!=base+0x2774a0d||server_context!=1||!context||
       !read(context,&actor,8)||!actor||!read(actor,&vt,8)||vt!=base+0x5b1e2b0||
       !read(actor+0x5e,&state,2)||(state&0x60))return 0;
    return actor;
}
}
