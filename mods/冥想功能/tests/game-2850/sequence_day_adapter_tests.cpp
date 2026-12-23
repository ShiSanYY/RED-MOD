#include "observer_host.hpp"
#include "meditation_day_clock.hpp"
#include <atomic>
#include <iostream>
#include <stdexcept>
using Address=std::uintptr_t;
using meditation::observer_host::Memory;
Address image_base{};bool fixture_seated=true;
#define SPEED_FIXTURE
#define SEQUENCE_DAY_TARGET
#include "sequence_speed.inl"
void check(bool b){if(!b)throw std::runtime_error("day adapter failed");}
std::int64_t raw_time{};unsigned calls{};bool space=true;
BOOL WINAPI qpc_mock(LARGE_INTEGER* p){check(GetLastError()==17);++calls;p->QuadPart=raw_time;SetLastError(23);return TRUE;}
SHORT WINAPI key_mock(int){SetLastError(99);return space?SHORT(0x8000):0;}
int main(){
    speed_enabled=true;real_counter=&qpc_mock;real_key=&key_mock;
    check(speed_clock.begin(0,1000,{meditation::day_clock::from_visible(10800000),12}));
    LARGE_INTEGER result{};raw_time=5000;SetLastError(17);speed_counter(&result);
    check(result.QuadPart==1800000&&GetLastError()==23&&calls==1);
    space=false;raw_time=6000;SetLastError(17);speed_counter(&result);check(result.QuadPart==2160000&&!speed_clock.active());
    raw_time=7000;SetLastError(17);speed_counter(&result);check(result.QuadPart==2161000&&calls==3);
    check(speed_clock.begin(7000,1000,{meditation::day_clock::from_visible(10800000),12}));
    fixture_seated=false;raw_time=7001;SetLastError(17);speed_counter(&result);check(!speed_clock.active());
    std::cout<<"PASS actual target QPC wrapper: budget, cancellation, foreground eligibility, original once and LastError preserved\n";
}
