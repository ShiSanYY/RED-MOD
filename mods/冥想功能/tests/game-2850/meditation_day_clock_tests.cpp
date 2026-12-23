#include "meditation_day_clock.hpp"
#include <iostream>
#include <stdexcept>
using namespace meditation::day_clock;
void check(bool b){if(!b)throw std::runtime_error("day target check failed");}
int main(){
    // Every second across two days, including midnight and both night edges.
    for(std::uint64_t t=0;t<172800000;t+=1000)check(visible(from_visible(t))==t);
    check(from_visible(10800000)==5400000);check(from_visible(75600000)==70200000);
    for(std::uint64_t t=0;t<86400000;t+=60000){
        auto start=from_visible(t),end=from_visible(t+43200000);
        const double factor=double(end-start)/120000;
        check(factor>=270&&factor<=360);
        TargetClock clock;check(clock.sample(1000,true)==1000);
        check(clock.begin(1000,10000,{start,12}));
        auto last=std::int64_t(1000);
        for(int i=1;i<=100;++i){auto value=clock.sample(1000+i*1000,true);check(value>=last);last=value;}
        check(!clock.active());
        check(std::abs(last-(1000+std::int64_t((end-start)*10/12)))<=1);
        check(clock.sample(102000,false)==last+1000);
    }
    TargetClock cancelled;cancelled.sample(0,true);check(cancelled.begin(0,10000,{from_visible(10800000),12}));
    auto halfway=cancelled.sample(50000,false);check(!cancelled.active());
    check(cancelled.sample(60000,false)==halfway+10000);
    check(cancelled.sample(59000,true)==halfway+10000);
    check(!cancelled.begin(59000,10000,{0,12}));
    check(!cancelled.begin(60000,0,{0,12}));check(!cancelled.begin(60000,10000,{0,0}));
    std::cout<<"PASS all-day/night inverses, every-minute 12h targets, exact 10s budget, cancellation, backward counters and invalid inputs\n";
}
