#pragma once
#include <atomic>
#include <array>
#include <cstdint>
namespace meditation::repeatable {
// Exclusive reset is nonblocking. In-flight callbacks retain immutable cycle
// data; callbacks arriving during reset only forward to the original function.
class Callbacks {
    std::atomic<unsigned> readers{};
    static constexpr unsigned closed=0x80000000;
public:
    bool enter(){auto n=readers.load();while(!(n&closed)){if(readers.compare_exchange_weak(n,n+1))return true;}return false;}
    void leave(){readers.fetch_sub(1);}
    bool close(){unsigned n=0;return readers.compare_exchange_strong(n,closed);}
    void open(){readers.store(0);}
    struct Lease {Callbacks& owner;bool held;explicit Lease(Callbacks& o):owner(o),held(o.enter()){}~Lease(){if(held)owner.leave();}explicit operator bool()const{return held;}};
};
template<unsigned Capacity,class Value> class Records {
    struct Slot {std::atomic<unsigned> state{};Value data{};};
    std::array<Slot,Capacity> slots{};
public:
    static constexpr unsigned unavailable=Capacity;
    unsigned reserve(){for(unsigned i=0;i<Capacity;++i){unsigned n=0;if(slots[i].state.compare_exchange_strong(n,1))return i;}return unavailable;}
    Value& writable(unsigned i){return slots[i].data;}
    void publish(unsigned i){slots[i].state.store(2,std::memory_order_release);}
    const Value* ready(unsigned i)const{return slots[i].state.load(std::memory_order_acquire)==2?&slots[i].data:nullptr;}
    void consumed(unsigned i){slots[i].state.store(0,std::memory_order_release);}
};
}
