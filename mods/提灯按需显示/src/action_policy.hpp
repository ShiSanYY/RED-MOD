#pragma once
#include "action_guards.hpp"
#include <array>
#include <cstring>
namespace lantern {
// Resource nodes 4..7 are the empty right-hand ready/aim family. The separate
// basic_upper_lantern chart is never modified. Keep masks, events, conditions,
// and lower-body locomotion; substitute only both animation indices with idle 0.
inline bool action_matches(const ActionGuard& guard,const std::array<std::uint8_t,152>& bytes,bool changed) {
    for(unsigned i=0;i<bytes.size();++i) {
        const auto expected=changed&&i>=0x90&&i<0x94?0:guard.bytes[i];
        if(bytes[i]!=expected)return false;
    }
    return true;
}
template<class Definition> struct ActionLease {
    std::array<Definition,4> definitions{};std::array<bool,4> changed{};
    bool active()const {for(bool c:changed)if(c)return true;return false;}
    template<class Api> bool restore(Api& api) {
        bool ok=true;
        for(unsigned i=0;i<4;++i)if(changed[i]) {
            if(!api.owns(definitions[i])){changed[i]=false;continue;}
            std::array<std::uint8_t,152> bytes{};
            if(!api.read(definitions[i],bytes)){ok=false;continue;}
            if(!action_matches(action_guards[i+1],bytes,true)){changed[i]=false;continue;}
            if(!api.write(definitions[i],action_guards[i+1].bytes+0x90)){ok=false;continue;}
            changed[i]=false;
        }
        return ok;
    }
    template<class Api> bool apply(Api& api,const std::array<Definition,4>& next) {
        if(active())return false;
        for(unsigned i=0;i<4;++i) {
            std::array<std::uint8_t,152> bytes{};
            if(!api.owns(next[i])||!api.read(next[i],bytes)||!action_matches(action_guards[i+1],bytes,false))return false;
        }
        definitions=next;constexpr std::uint8_t idle[4]{};
        for(unsigned i=0;i<4;++i) {
            changed[i]=true;
            if(!api.write(next[i],idle)){restore(api);return false;}
        }
        return true;
    }
};
}
