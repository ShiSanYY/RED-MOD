#pragma once
#include <cstdint>
#include <limits>

namespace survival {
using Address=std::uintptr_t;
struct Resource {
    std::int32_t type{};
    std::int64_t current{},maximum{},extra{},minimum{};
};
struct Owner {
    Address actor{},root{},entries{};
    bool stable{}; std::uint32_t count{20};
};
struct Options { bool health{true},stamina{true},spirit{true}; };
// Static table row mapping for current EXE: Hp=0, Stamina=22, Mp=23.
// Adjacent live record positions still require a current-process preflight.
// Does not implement death handling, item cooldown or a live memory writer.
inline bool replacement(const Owner& owner,Address current_actor,Address entry,
                        const Resource& resource,const Options& options,
                        std::int64_t& requested) noexcept {
    if(!owner.stable||!owner.actor||owner.actor!=current_actor||!owner.root||!owner.entries)return false;
    if(owner.count==0||owner.count>64||entry<owner.entries)return false;
    const auto distance=entry-owner.entries;
    if(distance%0x90||distance/0x90>=owner.count)return false;
    switch(resource.type){
      case 0:if(!options.health)return false;break;
      case 22:if(!options.stamina)return false;break;
      case 23:if(!options.spirit)return false;break;
      default:return false;
    }
    if(resource.maximum<=0||resource.extra<0||resource.minimum<0||resource.current<0)return false;
    if(resource.extra>std::numeric_limits<std::int64_t>::max()-resource.maximum)return false;
    const auto upper=resource.maximum+resource.extra;
    if(resource.minimum>upper||resource.current>upper)return false;
    requested=upper;
    return true;
}
}

