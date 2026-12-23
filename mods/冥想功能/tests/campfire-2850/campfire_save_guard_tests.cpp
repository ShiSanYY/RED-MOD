#include "campfire_save_guard.hpp"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <cstdio>
#include <thread>
#include <array>
using namespace meditation::campfire;
int main(){
    SaveGuard guard;
    const Identity first{0x1000,0x2000,1},next{0x1000,0x2000,2};
    assert(!guard.protect({},17));assert(!guard.protect(first,0));
    assert(guard.protect(first,17));
    assert(!guard.protect(next,18));
    std::array<std::thread,4> readers;
    for(auto& t:readers)t=std::thread([&]{for(int i=0;i<10000;++i){
        assert(guard.suppress(0x1000,17));
        assert(!guard.suppress(0x1000,18));
        assert(!guard.suppress(0x3000,17));
    }});
    for(auto& t:readers)t.join();
    assert(!guard.retire(next));assert(guard.suppress(0x1000,17));
    assert(guard.retire(first));assert(!guard.suppress(0x1000,17));
    assert(guard.protect(next,18));assert(!guard.retire(first));
    assert(!guard.suppress(0x1000,17));assert(guard.suppress(0x1000,18));
    assert(guard.retire(next));
    std::puts("PASS: own-only save exclusion, unrelated actors, recycled identity, stale cleanup, concurrent readers");
}
