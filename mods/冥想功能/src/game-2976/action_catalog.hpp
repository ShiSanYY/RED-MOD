#pragma once
#include "sequence_request.hpp"
namespace actions {
inline constexpr std::array<meditation::sequence_request::Definition,11> definitions{{
    {0xf427000000000ULL,0x1e30f991,0x20000001,"cd_seq_skill_learned_basic"},
    {0xf424d00000000ULL,0x81b28afa,0x20000001,"cd_seq_skill_learned_mp"},
    {0xf424c00000000ULL,0x9f1e2749,0x20000001,"cd_seq_skill_learned_hp"},
    {0xf424e00000000ULL,0x9d1ce57c,0x20000001,"cd_seq_skill_learned_sp"},
    {0xf425600000000ULL,0x3e44328,0x20000001,"cd_seq_skill_learned_basic_01"},
    {0xf424f00000000ULL,0x482ff148,0x20000001,"cd_seq_skill_learned_mana_01"},
    {0xf425700000000ULL,0x9bee354a,0x20000001,"cd_seq_skill_learned_basic_02"},
    {0xf425000000000ULL,0x97a06638,0x20000001,"cd_seq_skill_learned_mana_02"},
    {0xf425800000000ULL,0xa7b38d01,0x20000001,"cd_seq_skill_learned_basic_03"},
    {0xf425100000000ULL,0x63648428,0x20000001,"cd_seq_skill_learned_mana_03"},
    {0xf425900000000ULL,0xbfd4958d,0x20000001,"cd_seq_skill_learned_basic_04"}
}};
}
