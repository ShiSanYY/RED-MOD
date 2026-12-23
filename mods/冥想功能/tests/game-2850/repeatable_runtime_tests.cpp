#define SEQUENCE_REPEATABLE
#include "sequence_trial_gate.hpp"
#include "repeatable_runtime.hpp"
#undef NDEBUG
#include <cassert>
#include <iostream>
#include <thread>
int main(){
    meditation::sequence_trial::Gate gate;
    for(unsigned i=1;i<=1000;++i){
        assert(gate.arm(i,i*100));assert(!gate.arm(i+1,i*100));
        assert(gate.take(i*100+1)==i);assert(!gate.take(i*100+2));
        assert(!gate.arm(i+1,i*100+3));assert(gate.finish_cycle());assert(!gate.arm(i,i*100+4));
    }
    assert(gate.arm(1001,200000));gate.cancel();assert(!gate.take(200001));assert(gate.finish_unclaimed());
    assert(gate.arm(1002,200000));gate.expire(210000);assert(!gate.take(210001));assert(gate.finish_unclaimed());
    meditation::repeatable::Callbacks callbacks;
    {meditation::repeatable::Callbacks::Lease lease(callbacks);assert(lease);assert(!callbacks.close());}
    assert(callbacks.close());{meditation::repeatable::Callbacks::Lease lease(callbacks);assert(!lease);}callbacks.open();
    {meditation::repeatable::Callbacks::Lease lease(callbacks);assert(lease);}
    meditation::repeatable::Records<8,unsigned> records;
    std::thread producer([&]{for(unsigned n=1;n<=10000;++n){unsigned i;while((i=records.reserve())==records.unavailable)std::this_thread::yield();records.writable(i)=n;records.publish(i);}});
    unsigned received=0;unsigned long long total=0;
    while(received<10000){for(unsigned i=0;i<8;++i)if(auto value=records.ready(i)){total+=*value;++received;records.consumed(i);}}
    producer.join();assert(total==50005000);
    std::cout<<"PASS 1000 reusable cycles, busy/stale command rejection, expiry/cancel recovery, callback reset exclusion, 10000 concurrent reusable log records\n";
}
