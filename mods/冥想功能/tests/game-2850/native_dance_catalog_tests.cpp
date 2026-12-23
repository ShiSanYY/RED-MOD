#include "native_dance_catalog.hpp"
#include "native_clip_resolver.hpp"
#include <iostream>
#include <stdexcept>
void check(bool yes){if(!yes)throw std::runtime_error("native dance catalog failed");}
int main(){std::minstd_rand random(71);std::array<unsigned,5> counts{};
    for(auto& d:meditation::sequence_trial::dance_definitions)check(meditation::native::name_hash(d.verified_name)==d.name_hash);
    for(int i=0;i<2000;++i){auto selected=meditation::sequence_trial::select_cached_dance([](const auto&){return true;},random);check(bool(selected));++counts[*selected];}
    for(auto count:counts)check(count>200&&count<600);
    check(!meditation::sequence_trial::select_cached_dance([](const auto&){return false;},random));
    for(int i=0;i<100;++i)check(meditation::sequence_trial::select_cached_dance([](const auto& d){return d.verified_name=="cd_seq_skill_learned_sword_02";},random)==2);
    std::cout<<"PASS five exact name/hash pairs, all variants selected, missing resources excluded, empty catalog refused\n";
}
