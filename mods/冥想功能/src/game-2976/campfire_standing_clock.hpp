#pragma once
#include "campfire_lifetime.hpp"
#include <atomic>

namespace meditation::campfire {
// begin/stand run on the meditation update thread; bind/expired/clear run
// under the native service guard. Only the completed time crosses threads.
class StandingClock {
    std::uint64_t requested_{},bound_{},started_at_{};
    bool waiting_{},started_{};
    std::atomic<std::uint64_t> completed_{},time_{};
public:
    std::uint64_t begin(){waiting_=true;return ++requested_;}
    bool needs_start() const{return waiting_;}
    void stand(std::uint64_t now){
        if(!waiting_)return;
        completed_.store(0);time_.store(now);completed_.store(requested_);
        waiting_=false;
    }
    void bind(std::uint64_t request){bound_=request;started_=false;}
    void clear(){bound_=0;started_=false;}
    bool expired(std::uint64_t now){
        if(!bound_)return false;
        if(!started_){
            const auto id=completed_.load();
            if(id!=bound_)return false;
            const auto time=time_.load();
            if(completed_.load()!=id)return false;
            started_at_=time;started_=true;
        }
        return now<started_at_||now-started_at_>=day_ms;
    }
};
}
