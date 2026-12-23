#pragma once
#include "meditation_day_clock.hpp"

namespace meditation::day_clock {
// Game-thread controller. Uses real elapsed time; never scales animation clocks.
// Long update gaps (pause/loading) do not produce a catch-up jump.
class WorldAdvance {
    std::int64_t last_{};
    long double elapsed_{};
    std::uint64_t start_{};
    bool active_{};
public:
    void cancel(){active_=false;elapsed_=0;}
    bool advance(std::int64_t now,std::int64_t frequency,std::uint64_t current,
                 bool eligible,std::uint64_t& target){
        target=current;
        if(!eligible||frequency<=0||frequency>1000000000||now<0){cancel();return false;}
        if(!active_){last_=now;start_=current;elapsed_=0;active_=true;return false;}
        if(now<last_){cancel();return false;}
        auto delta=now-last_;last_=now;
        if(delta>frequency/4){start_=current;elapsed_=0;return false;}
        elapsed_+=static_cast<long double>(delta)/frequency;
        const auto desired=static_cast<long double>(start_)+elapsed_*4320000.0L;
        if(desired>=static_cast<long double>(UINT32_MAX)*86400000.0L){cancel();return false;}
        target=static_cast<std::uint64_t>(desired);
        // A scripted clock replacement must not be fought or rewound.
        if(current>target+60000 || target>current+1200000){cancel();target=current;return false;}
        return target>current;
    }
};
inline Stamp stamp_at(std::uint64_t visible_ms,std::uint16_t rate,std::uint64_t tick){
    Stamp s{};s.day=static_cast<std::uint32_t>(visible_ms/86400000);
    auto rem=visible_ms%86400000;s.hour=static_cast<std::uint32_t>(rem/3600000);rem%=3600000;
    s.minute=static_cast<std::uint32_t>(rem/60000);rem%=60000;
    s.second=static_cast<std::uint32_t>(rem/1000);s.ms=static_cast<std::uint32_t>(rem%1000);
    s.weekday=static_cast<std::uint8_t>(s.day%7);s.rate=rate;s.tick=tick;return s;
}
}
