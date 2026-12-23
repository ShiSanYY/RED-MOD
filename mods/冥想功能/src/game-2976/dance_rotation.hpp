#pragma once
#include "dance_catalog.hpp"
#include <atomic>
namespace meditation {
class DanceRotation {
    std::atomic<int> next_{-1};
public:
    bool initialized()const{return next_.load(std::memory_order_acquire)>=0;}
    template<class Random> std::optional<unsigned> select(std::uint8_t available,Random& random){
        if(available&~0x1fu)return {};
        int next=next_.load(std::memory_order_acquire);
        if(next<0){
            // Match F12: do not narrow first-use randomness to cached subsets.
            if(available!=0x1fu)return {};
            auto choice=choose_dance(available,random);if(!choice)return {};
            int expected=-1;
            if(next_.compare_exchange_strong(expected,int(*choice),std::memory_order_acq_rel))next=int(*choice);
            else next=expected;
        }
        // Strict numerical order: unavailable next animation is refused,
        // never replaced with the previous animation or a second random pick.
        return available&(1u<<next)?std::optional<unsigned>(unsigned(next)):std::nullopt;
    }
    bool started(unsigned index){
        if(index>=5)return false;
        int expected=int(index);
        return next_.compare_exchange_strong(expected,int((index+1)%5),std::memory_order_acq_rel);
    }
};
}
