#ifdef NDEBUG
#undef NDEBUG
#endif
#define SEQUENCE_REPEATABLE
#include "shared_entry.hpp"
#include "sequence_ready_claim.hpp"
#include "action_rotation.hpp"
#include "action_catalog.hpp"
#include <cassert>
#include <cstdio>
int main(){
    meditation::SharedEntry g;using meditation::Entry;
    assert(g.request(Entry::meditation,1,10));
    assert(!g.request(Entry::action,2,11)&&!g.action());
    assert(!meditation::sequence_trial::take_ready(g,12,false,false));
    assert(!meditation::sequence_trial::take_ready(g,12,true,true));
    assert(g.take(13)==1&&g.meditation_claimed());
    assert(!g.request(Entry::action,3,14)&&!g.action());
    assert(g.finish_cycle());
    assert(g.request(Entry::action,4,15));
    assert(!g.request(Entry::meditation,5,16)&&g.action());
    assert(g.take(17)==4&&!g.meditation_claimed());
    assert(g.can_reset(0,false)); // preparation refusal is recoverable
    assert(!g.can_reset(123,false)); // not started yet is NOT completion
    assert(g.can_reset(123,true)); // native finalizer has returned
    assert(!g.request(Entry::meditation,6,18)&&g.action());
    assert(g.finish_cycle());
    assert(g.request(Entry::action,7,20));g.expire(10020);
    assert(g.finish_unclaimed()&&g.request(Entry::meditation,8,10021)&&!g.action());
    g.cancel();assert(g.finish_unclaimed());
    for(unsigned seed=1;seed<=128;++seed){
        actions::Rotation<11> rotation;std::mt19937 random(seed);
        assert(!rotation.select(0x3ff,random));auto first=rotation.select(0x7ff,random);assert(first);
        for(unsigned n=0;n<33;++n){auto c=rotation.select(0x7ff,random);assert(c&&*c==(*first+n)%11);
            assert(rotation.select(0x7ff,random)==c);assert(rotation.started(*c));}
    }
    for(auto d:actions::definitions){
        meditation::sequence_request::FreshContext c{7,(7ull<<32)|1,{1,2,3},0};
        auto p=meditation::sequence_request::prepare(d,c);assert(p&&p->binding.slot==0x20000001);
        d.slot^=3;assert(!meditation::sequence_request::prepare(d,c));
    }
    for(auto name:{"cd_seq_skill_learned_lower_02","cd_seq_skill_learned_shield_02","cd_seq_skill_learned_bow","cd_seq_quest_cutscene"})assert(!meditation::sequence_request::known_dance_name(name));
    puts("PASS shared F11/F12 exclusion, pending/claimed/rejected/expired recovery, finalizer requirement, all 11 bindings and rotation");
}
