#pragma once
#include <cstdint>
#include <limits>

namespace meditation {
// Caller serializes access. Changing rate preserves the accumulated timestamp;
// restoring 1x changes its slope, never jumps back to the raw system clock.
class ScaledClock {
    std::int64_t raw_{},value_{};unsigned rate_{1};bool initialized_{};
public:
    std::int64_t sample(std::int64_t raw,unsigned next_rate){
        if(!initialized_){raw_=value_=raw;initialized_=true;}
        if(raw>raw_){
            const auto delta=std::uint64_t(raw)-std::uint64_t(raw_);
            const auto room=std::uint64_t(std::numeric_limits<std::int64_t>::max())-std::uint64_t(value_);
            value_=delta>room/rate_?std::numeric_limits<std::int64_t>::max():std::int64_t(std::uint64_t(value_)+delta*rate_);
            raw_=raw;
        }
        rate_=next_rate==5?5:1;return value_;
    }
};
inline bool speed_eligible(std::uint64_t now,std::uint64_t heartbeat,bool foreground,bool space,bool direction){
    return heartbeat&&now>=heartbeat&&now-heartbeat<=100&&foreground&&space&&!direction;
}
}
