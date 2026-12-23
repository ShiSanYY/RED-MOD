#include "meditation_weather.hpp"
#include <map>
#include <vector>
#include <iostream>
#include <stdexcept>
using namespace meditation;
void check(bool b){if(!b)throw std::runtime_error("weather contract check failed");}
struct Memory{
    std::map<std::uintptr_t,std::vector<unsigned char>> cells;
    template<class T>void put(std::uintptr_t at,T value){auto* p=reinterpret_cast<unsigned char*>(&value);cells[at]={p,p+sizeof(value)};}
    bool read(std::uintptr_t at,void* out,std::size_t n){auto i=cells.find(at);if(i==cells.end()||i->second.size()!=n)return false;std::memcpy(out,i->second.data(),n);return true;}
};
int main(){
    // Integrate a full twelve-hour passage from every starting minute. This
    // catches the doubled native night rate and both midnight/03:00 boundaries.
    for(unsigned minute=0;minute<1440;++minute){
        const std::uint64_t start=86400000ULL*100+minute*60000ULL;
        double sum{};
        for(unsigned frame=1;frame<=600;++frame){
            auto a=start+(frame-1)*72000ULL,b=start+frame*72000ULL;
            auto factor=weather::multiplier(a,b,1.0/60,12);
            check(factor>=180&&factor<=360);sum+=weather::delta(1.f/60,factor,true);
        }
        double expected=double(day_clock::from_visible(start+43200000)-day_clock::from_visible(start))/12000;
        check(std::abs(sum-expected)<0.002);
    }
    check(weather::multiplier(100,90,.016,12)==0);
    check(weather::multiplier(100,110,.3,12)==0);
    check(weather::multiplier(100,110,.016,0)==0);
    check(weather::delta(.02f,360,false)==.02f);
    check(weather::delta(.3f,360,true)==.3f);
    check(weather::delta(-.02f,360,true)==-.02f);
    check(weather::delta(.02f,INFINITY,true)==.02f);
    check(std::isnan(weather::delta(NAN,360,true)));
    Memory m;using A=std::uintptr_t;
    const A base=0x140000000,engine=0x200000,env=0x300000,manager=0x400000,script=0x500000,ref=0x600000;
    m.put(base+0x6b52ff0,engine);m.put(engine,base+0x5c355c8);m.put(engine+0x68,env);
    m.put(env,base+0x5c04768);m.put(env+0xee0,manager);m.put(manager,base+0x5c34ff8);
    m.put(manager+0xe8,env);m.put(manager+0x31,std::uint8_t(0));
    check(weather::receiver(m,base,manager,0));check(!weather::receiver(m,base,script,0));
#ifdef SEQUENCE_WEATHER_NATIVE
    check(weather::receiver(m,base,manager,3));check(!weather::receiver(m,base,script,3));
#endif
    for(unsigned kind=1;kind<=2;++kind){
        m.put(script,base+weather::script_vtables[kind]);m.put(script+0x18,ref);m.put(ref+8,A(0x700028));
        check(weather::receiver(m,base,script,kind));
        m.put(script,A(0));check(!weather::receiver(m,base,script,kind));
    }
    m.put(manager+0x31,std::uint8_t(1));check(!weather::receiver(m,base,manager,0));
    m.put(manager+0x31,std::uint8_t(0));m.put(manager+0xe8,A(0x999999));check(!weather::receiver(m,base,manager,0));
    check(!weather::receiver(m,base,manager,weather::tick_count));
    std::cout<<"PASS native weather clock: 1440 twelve-hour integrations; native night rate; invalid and paused deltas unchanged; exact weather receiver ownership and manual-weather exclusion\n";
}
