#include "resource_policy.hpp"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <cstdio>
using namespace survival;
int main(){
    Owner player{0x100000,0x200000,0x300000,true};Options enabled;
    Resource hp{0,100,100,0,0};std::int64_t value=0;
    assert(replacement(player,player.actor,player.entries,hp,enabled,value)&&value==100);
    // Fatal resource reduction intercepted before committing zero.
    value=std::numeric_limits<std::int64_t>::min();
    assert(replacement(player,player.actor,player.entries,hp,enabled,value)&&value==100);
    Resource stamina{22,50,200,25,0};
    assert(replacement(player,player.actor,player.entries+0x6c0,stamina,enabled,value)&&value==225);
    Resource spirit{23,1,300,0,0};
    assert(replacement(player,player.actor,player.entries+0x750,spirit,enabled,value)&&value==300);
    assert(!replacement(player,player.actor,player.entries+1,spirit,enabled,value));
    assert(!replacement(player,player.actor,player.entries+20*0x90,spirit,enabled,value));
    value=7;assert(!replacement(player,0x900000,player.entries,hp,enabled,value)&&value==7);
    assert(!replacement(player,player.actor,0x900000,hp,enabled,value)&&value==7);
    auto invalid=player;invalid.stable=false;
    assert(!replacement(invalid,player.actor,player.entries,hp,enabled,value));
    invalid=player;invalid.root=0;assert(!replacement(invalid,player.actor,player.entries,hp,enabled,value));
    auto disabled=enabled;disabled.health=false;
    assert(!replacement(player,player.actor,player.entries,hp,disabled,value));
    auto bad=hp;bad.type=17;assert(!replacement(player,player.actor,player.entries,bad,enabled,value));
    bad=stamina;bad.type=19;assert(!replacement(player,player.actor,player.entries+0x5a0,bad,enabled,value));
    bad=spirit;bad.type=20;assert(!replacement(player,player.actor,player.entries+0x630,bad,enabled,value));
    bad=hp;bad.maximum=0;assert(!replacement(player,player.actor,player.entries,bad,enabled,value));
    bad=hp;bad.extra=-1;assert(!replacement(player,player.actor,player.entries,bad,enabled,value));
    bad=hp;bad.extra=INT64_MAX;assert(!replacement(player,player.actor,player.entries,bad,enabled,value));
    bad=hp;bad.current=101;assert(!replacement(player,player.actor,player.entries,bad,enabled,value));
    bad=hp;bad.minimum=101;assert(!replacement(player,player.actor,player.entries,bad,enabled,value));
    // New controlled actors work without retaining old addresses.
    for(unsigned i=1;i<=1000;++i){
        Owner next{0x400000+i*0x1000u,0x900000+i*0x1000u,0x1200000+i*0x1000u,true};
        assert(replacement(next,next.actor,next.entries,hp,enabled,value));
        assert(!replacement(player,next.actor,player.entries,hp,enabled,value));
    }
    std::puts("19 resource/ownership boundary cases and 1000 character-switch simulations passed. Not game validation.");
}
