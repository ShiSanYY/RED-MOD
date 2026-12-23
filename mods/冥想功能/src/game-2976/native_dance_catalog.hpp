#pragma once
#include "sequence_request.hpp"
#include "dance_catalog.hpp"
namespace meditation::sequence_trial {
// All five category-4 key/name pairs were independently read from the current
// cached catalog. Full original sequences retain equipment and effect events.
inline constexpr std::array<meditation::sequence_request::Definition,5> dance_definitions{{
    {0xf424800000000ULL,0xa5d01a92,0x20000001,"cd_seq_skill_learned_sword"},
    {0xf424b00000000ULL,0xcd74dea6,0x20000001,"cd_seq_skill_learned_sword_01"},
    {0xf424a00000000ULL,0x48e32659,0x20000001,"cd_seq_skill_learned_sword_02"},
    {0xf425200000000ULL,0x186720a1,0x20000001,"cd_seq_skill_learned_sword_03"},
    {0xf425300000000ULL,0x8daa6d3f,0x20000001,"cd_seq_skill_learned_sword_04"}
}};
template<class Cached,class Random> std::optional<unsigned> select_cached_dance(Cached&& cached,Random& random){
    std::uint8_t mask{};
    for(unsigned i=0;i<dance_definitions.size();++i)if(cached(dance_definitions[i]))mask|=std::uint8_t(1u<<i);
    return meditation::choose_dance(mask,random);
}
}
