#include "dance_rotation.hpp"
#include <cstdio>
#include <cstdlib>
void check(bool v){if(!v){std::puts("rotation test failed");std::exit(1);}}
int main(){
    for(unsigned seed=0;seed<100;++seed){
        meditation::DanceRotation order;std::minstd_rand random(seed+1);
        auto first=order.select(31,random);check(first.has_value());
        const auto state=random;
        check(order.select(31,random)==first&&random==state); // Refused preparation doesn't consume a step.
        for(unsigned i=0;i<100;++i){
            const unsigned want=(*first+i)%5;
            check(order.select(31,random)==want&&random==state);
            check(!order.select(std::uint8_t(31^(1<<want)),random)); // Never skip unavailable successor.
            check(order.select(31,random)==want);
            check(order.started(want));check(!order.started(want));
        }
    }
    meditation::DanceRotation none;std::minstd_rand random(9);
    check(!none.select(0,random)&&!none.initialized());check(!none.select(255,random));
    for(unsigned mask=0;mask<31;++mask){const auto saved=random;
        check(!none.select(mask,random)&&!none.initialized()&&random==saved);}
    auto start=none.select(31,random);check(start.has_value());
    check(none.started(*start));check(none.select(31,random)==(*start+1)%5);
    std::puts("PASS all 31 incomplete masks rejected without RNG use or initialization; 100 random starts x 100 sequential starts; one RNG choice per process, 04->00 wrap, no commit on refusal, strict unavailable successor");
}
