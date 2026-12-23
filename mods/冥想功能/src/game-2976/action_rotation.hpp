#pragma once
#include <atomic>
#include <optional>
#include <random>
namespace actions {
// Same first-random/commit-on-start contract as the accepted DanceRotation.
template<unsigned Count> class Rotation {
    static_assert(Count>0&&Count<32);
    std::atomic<int> next_{-1};
public:
    bool initialized()const{return next_.load(std::memory_order_acquire)>=0;}
    template<class Random> std::optional<unsigned> select(unsigned available,Random& random){
        constexpr unsigned full=(1u<<Count)-1;
        if(available&~full)return {};
        int next=next_.load(std::memory_order_acquire);
        if(next<0){
            // Require the whole catalog on first use: every listed action gets
            // equal chance, and the advertised rotation cannot silently shrink.
            if(available!=full)return {};
            const int choice=int(std::uniform_int_distribution<unsigned>(0,Count-1)(random));
            int expected=-1;
            next=next_.compare_exchange_strong(expected,choice,std::memory_order_acq_rel)?choice:expected;
        }
        return available&(1u<<next)?std::optional<unsigned>(unsigned(next)):std::nullopt;
    }
    bool started(unsigned index){
        if(index>=Count)return false;
        int expected=int(index);
        return next_.compare_exchange_strong(expected,int((index+1)%Count),std::memory_order_acq_rel);
    }
};
}
