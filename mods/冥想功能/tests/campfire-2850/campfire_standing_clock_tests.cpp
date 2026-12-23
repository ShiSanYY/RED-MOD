#ifdef NDEBUG
#undef NDEBUG
#endif
#include "campfire_standing_clock.hpp"
#include <cassert>
#include <cstdio>
int main(){
    using namespace meditation::campfire;
    StandingClock clock;
    auto id=clock.begin();clock.bind(id);
    assert(clock.needs_start());
    assert(!clock.expired(day_ms*100)); // Many accelerated days while seated.
    const auto standing=day_ms*100;
    clock.stand(standing);
    assert(!clock.needs_start());
    assert(!clock.expired(standing+3*3600000)); // Native wait still counts.
    assert(!clock.expired(standing+day_ms-1));
    assert(clock.expired(standing+day_ms));
    clock.clear();assert(!clock.expired(standing+day_ms));
    id=clock.begin();clock.bind(id);
    assert(!clock.expired(standing+day_ms*5)); // Prior completion cannot arm replacement.
    clock.stand(standing+day_ms*5);
    assert(!clock.expired(standing+day_ms*5));
    assert(clock.expired(standing+day_ms*5-1)); // Clock rollback handled.
    clock.clear();id=clock.begin();clock.stand(standing);
    clock.bind(id);assert(clock.expired(standing+day_ms)); // Delayed native callback does not shift start.
    clock.stand(standing+day_ms);assert(clock.expired(standing+day_ms)); // Exactly once.
    std::puts("PASS: countdown starts on standing; meditation acceleration excluded; native waiting, replacement and delayed callback covered");
}
