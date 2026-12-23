#ifdef NDEBUG
#undef NDEBUG
#endif
#define SEQUENCE_REPEATABLE
#include "shared_entry.hpp"
#include <cassert>
int main(){
    using meditation::Entry;meditation::SharedEntry g;
    assert(g.request(Entry::direct_sit,1,0)&&g.direct()&&!g.action());
    assert(!g.request(Entry::meditation,2,1)&&g.direct());
    assert(!g.request(Entry::action,3,1)&&g.direct());
    assert(g.take(2)==1&&g.meditation_claimed()&&g.can_reset(0,false));
    assert(g.finish_cycle());
    assert(g.request(Entry::meditation,4,3)&&!g.direct());
    g.cancel();assert(g.finish_unclaimed());
    assert(g.request(Entry::direct_sit,5,4));g.expire(10004);assert(g.finish_unclaimed());
    assert(g.request(Entry::action,6,10005)&&!g.direct()&&g.action());
}
