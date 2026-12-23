#pragma once
#include <cstdint>
namespace survival {
struct Cooldown {std::uint32_t available{},maximum{};std::uint64_t period{},end{};};
static_assert(sizeof(Cooldown)==24);
// Keep the positive native period: the engine divides by it in two paths.
// Immediate readiness is represented by full charges and no future deadline.
inline bool ready_necklace(bool owned,std::uint16_t row,Cooldown& c){
 if(!owned||row!=3659||c.maximum!=1||c.available>c.maximum||c.period!=1800000)return false;
 c.available=c.maximum;c.end=0;return true;
}
inline std::uintptr_t reject_death_flags(std::uintptr_t flags,bool owned){return owned?flags&~std::uintptr_t(0x40):flags;}
}
