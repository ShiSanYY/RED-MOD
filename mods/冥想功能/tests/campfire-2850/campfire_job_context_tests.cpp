#ifdef NDEBUG
#undef NDEBUG
#endif
#include "campfire_job_context.hpp"
#include <cassert>
#include <cstring>
#include <cstdio>
int main(){
    using A=std::uintptr_t;
    constexpr A base=0x10000000,context=0x20000,actor=0x30000;
    A selected=actor,vt=base+0x5a05ad8;std::uint16_t state=0x10;
    auto read=[&](A at,void* output,std::size_t n){
        if(at==context&&n==8){std::memcpy(output,&selected,8);return true;}
        if(at==actor&&n==8){std::memcpy(output,&vt,8);return true;}
        if(at==actor+0x5e&&n==2){std::memcpy(output,&state,2);return true;}
        return false;
    };
    auto get=[&](A caller,unsigned char role){return meditation::campfire::job_actor(read,base,caller,context,role);};
    assert(get(base+0x26b28bd,1)==actor);
    assert(!get(base+0x26b28be,1));
    assert(!get(base+0x26b28bd,0)); // Client context that must never create.
    assert(!get(base+0x26b28bd,2));
    state=0x20;assert(!get(base+0x26b28bd,1));
    state=0x40;assert(!get(base+0x26b28bd,1));
    state=0x10;vt=base+0x54778f8;assert(!get(base+0x26b28bd,1));
    vt=base+0x5a05ad8;selected=0;assert(!get(base+0x26b28bd,1));
    std::puts("PASS: native dispatcher caller, server TLS role, live server actor required; client/dead/unknown rejected");
}
