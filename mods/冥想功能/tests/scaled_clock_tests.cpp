#include "scaled_clock.hpp"
#include <stdexcept>
#include <iostream>
void check(bool value){if(!value)throw std::runtime_error("scaled clock assertion failed");}
int main(){
    meditation::ScaledClock c;
    check(c.sample(100,1)==100);check(c.sample(120,5)==120);
    check(c.sample(130,5)==170);check(c.sample(140,1)==220);
    check(c.sample(150,1)==230);check(c.sample(149,5)==230);
    check(c.sample(160,1)==280);
    for(int i=0;i<1000;++i){auto a=c.sample(161+i*2,5);auto b=c.sample(162+i*2,1);check(b-a==5);}
    meditation::ScaledClock limit;const auto max=INT64_MAX;
    check(limit.sample(max-2,5)==max-2);check(limit.sample(max,1)==max);
    using meditation::speed_eligible;
    check(speed_eligible(105,100,true,true,false));
    check(!speed_eligible(201,100,true,true,false));
    check(!speed_eligible(99,100,true,true,false));
    check(!speed_eligible(105,0,true,true,false));
    check(!speed_eligible(105,100,false,true,false));
    check(!speed_eligible(105,100,true,false,false));
    check(!speed_eligible(105,100,true,true,true));
    std::cout<<"PASS continuous 1x/5x transitions, 1000 cycles, backward raw time, overflow and release/focus/exit/stale-heartbeat restoration\n";
}
