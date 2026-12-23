#include "meditation_world_time.hpp"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <cstdio>
using namespace meditation::day_clock;
int main(){
    for(unsigned minute=0;minute<1440;++minute){
        WorldAdvance clock;std::uint64_t current=3*86400000ULL+minute*60000ULL,target{};
        const auto start=current;
        assert(!clock.advance(0,1000000,current,true,target));
        for(int frame=1;frame<=600;++frame){
            assert(clock.advance(frame*10000000LL/600,1000000,current,true,target));
            current=target;
        }
        assert(current-start==43200000);
        auto s=stamp_at(current,12,12345);
        assert(valid(s)&&s.weekday==s.day%7&&s.tick==12345);
        assert(visible(internal(s))<=current&&current-visible(internal(s))<=1);
        assert(!clock.advance(10010000,1000000,current,false,target));
        assert(!clock.advance(10020000,1000000,current,true,target));
        assert(!clock.advance(20000000,1000000,current,true,target));
        assert(clock.advance(20010000,1000000,current,true,target));
        assert(target-current==43200);
        assert(!clock.advance(19000000,1000000,current,true,target));
    }
    WorldAdvance clock;std::uint64_t target{};
    clock.advance(0,1000000,0,true,target);
    assert(!clock.advance(10000,1000000,86400000,true,target));
    assert(!clock.advance(10000,0,0,true,target));
    puts("world time: all start minutes, midnight, release, pause, reset passed");
}
