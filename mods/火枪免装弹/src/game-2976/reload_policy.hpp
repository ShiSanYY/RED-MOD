#pragma once
#include <cmath>
#include <cstdint>
namespace firearm {
// Table indices are pinned to the hash-verified chart; never weapon item IDs.
inline bool reload_entry(std::uint32_t table_index,std::uint16_t animation_a,std::uint16_t animation_b) {
    if(table_index<615||table_index>622||animation_a!=animation_b)return false;
    constexpr std::uint16_t animations[]{336,337,336,337,338,339,338,339};
    return animation_a==animations[table_index-615];
}
inline bool mounted_reload_entry(std::uint32_t table_index,std::uint16_t animation_a,std::uint16_t animation_b) {
    return table_index==81&&animation_a==39&&animation_b==39;
}
inline float trial_speed(unsigned mode,float elapsed,float delta,float speed,float duration) {
    if(mode!=2||!std::isfinite(elapsed)||!std::isfinite(delta)||!std::isfinite(speed)||!std::isfinite(duration)
       ||elapsed<0||delta<=0||delta>0.25f||speed<=0||speed>32||duration<0.1f||duration>15||elapsed>duration)return speed;
    // Advance through the existing native timeline, retaining its event processing.
    // This is a hypothesis requiring game verification, not a certified skip API.
    return speed*1024.0f;
}
}
