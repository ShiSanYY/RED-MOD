#pragma once
#include <array>
#include <cstdint>
#include <cstring>
#include <limits>
#include <algorithm>
#include <cmath>

namespace meditation::day_clock {
struct Stamp {std::uint32_t day,hour,minute,second,ms;std::uint8_t weekday,pad;std::uint16_t rate;std::uint64_t tick;};
static_assert(sizeof(Stamp)==32);
inline bool valid(const Stamp& s){return s.hour<24&&s.minute<60&&s.second<60&&s.ms<1000&&s.rate>0&&s.rate<=100;}
inline std::uint64_t internal(const Stamp& s){
    auto tod=((std::uint64_t(s.hour)*60+s.minute)*60+s.second)*1000+s.ms;
    tod=tod>=10800000&&tod<75600000?tod-5400000:(tod<10800000?tod:tod+64800000)/2;
    return std::uint64_t(s.day)*75600000+tod;
}
inline std::uint64_t visible(std::uint64_t t){
    auto day=t/75600000,rem=t%75600000;
    return day*86400000+(rem<5400000?rem*2:rem<70200000?rem+5400000:rem*2-64800000);
}
inline std::uint64_t from_visible(std::uint64_t t){
    Stamp s{};s.day=std::uint32_t(t/86400000);auto rem=t%86400000;
    s.hour=std::uint32_t(rem/3600000);rem%=3600000;s.minute=std::uint32_t(rem/60000);
    rem%=60000;s.second=std::uint32_t(rem/1000);s.ms=std::uint32_t(rem%1000);return internal(s);
}
struct Sample {std::uint64_t internal_ms{};std::uint16_t rate{};std::uint64_t tick{};std::uintptr_t component{};};
// Only the supported normal ClientField path. Overrides/frozen fields refuse.
template<class Memory> bool read(Memory& m,std::uintptr_t base,std::uintptr_t actor,Sample& out){
    using A=std::uintptr_t;A world{},holder{},region{},vt{},table{},component{},owner{},registry{},array{},entry{},again{};
    std::uint16_t key{};std::uint32_t count{};std::uint8_t frozen{},override{};Stamp s{},check{};
    std::uint64_t us{},origin{};std::int64_t offset{};
    auto p=[&](A a,A& v){return m.read(a,&v,8)&&v>=0x10000&&v<0x800000000000ULL;};
    if(!p(base+0x6c29760,world)||!p(world+0xc8,holder)||!p(holder,region)
        ||!p(region,vt)||vt!=base+0x54aae18||!m.read(region+0x17c,&frozen,1)||frozen
        ||!p(actor+0x68,table)||!p(table+0x1a0,component)||!p(component,vt)||vt!=base+0x54ad1c0
        ||!p(component+8,owner)||owner!=actor||!m.read(region+0x2b2,&key,2))return false;
    if(key!=65535){
        if(!p(base+0x6c2e620,registry)||!m.read(registry+8,&count,4)||count>65536||key>=count
            ||!p(registry+0x58,array)||!p(array+key*8,entry)||!m.read(entry+0x69,&override,1)||override)return false;
    }
    if(!m.read(base+0x6931d48,&s,32)||!valid(s)||!m.read(base+0x6b4ee00,&us,8)
        ||!m.read(base+0x6b4ee08,&origin,8)||!origin||!m.read(base+0x6c29a08,&offset,8)
        ||us/1000>std::uint64_t(INT64_MAX)-origin)return false;
    auto now=std::int64_t(us/1000+origin);
    if((offset>0&&now>INT64_MAX-offset)||(offset<0&&now<INT64_MIN-offset))return false;
    now+=offset;
    if(now<0||std::uint64_t(now)<s.tick||std::uint64_t(now)-s.tick>86400000)return false;
    if(!m.read(base+0x6931d48,&check,32)||std::memcmp(&s,&check,32)
        ||!p(base+0x6c29760,again)||again!=world||!p(holder,again)||again!=region
        ||!p(actor+0x68,again)||again!=table||!p(table+0x1a0,again)||again!=component)return false;
    out={internal(s)+(std::uint64_t(now)-s.tick)*s.rate,s.rate,std::uint64_t(now),component};return true;
}

// Add exactly the planned extra QPC ticks across ten real seconds. All calls
// serialized by the adapter lock. Cancellation retains elapsed clock offset.
class TargetClock {
    std::int64_t raw_{},value_{},start_{},duration_{};
    std::uint64_t extra_{},applied_{};bool initialized_{},active_{};
public:
    bool active()const{return active_;}
    std::int64_t sample(std::int64_t raw,bool eligible){
        if(!initialized_){raw_=value_=raw;initialized_=true;}
        if(raw>raw_){
            auto delta=std::uint64_t(raw)-std::uint64_t(raw_);
            if(active_){
                auto elapsed=std::min(std::uint64_t(raw)-std::uint64_t(start_),std::uint64_t(duration_));
                auto expected=std::uint64_t((static_cast<long double>(elapsed)*extra_)/duration_);
                const auto add=expected-applied_;
                delta=delta>UINT64_MAX-add?UINT64_MAX:delta+add;applied_=expected;
                if(elapsed==std::uint64_t(duration_))active_=false;
            }
            const auto room=std::uint64_t(INT64_MAX)-std::uint64_t(value_);
            value_=delta>room?INT64_MAX:std::int64_t(std::uint64_t(value_)+delta);raw_=raw;
        }
        if(!eligible)active_=false;
        return value_;
    }
    bool begin(std::int64_t raw,std::int64_t frequency,const Sample& s){
        if(active_||frequency<=0||frequency>1000000000||!s.rate||s.rate>100)return false;
        sample(raw,false);
        if(raw<raw_)return false;
        const auto target=from_visible(visible(s.internal_ms)+43200000);
        if(target<=s.internal_ms)return false;
        const long double seconds=static_cast<long double>(target-s.internal_ms)/(1000*s.rate);
        if(seconds<=10||seconds>10000)return false;
        duration_=frequency*10;extra_=std::uint64_t((seconds-10)*frequency);
        start_=raw;applied_=0;active_=true;return true;
    }
};
}
