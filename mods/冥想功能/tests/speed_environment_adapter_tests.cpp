#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "meditation_environment_speed.hpp"
#include "safetyhook.hpp"
#include <xmmintrin.h>
#include <atomic>
#include <map>
#include <vector>
#include <optional>
#include <cstdio>
#include <iostream>
#include <stdexcept>
#include <cstring>
#include <array>
using Address=std::uintptr_t;
void check(bool b){if(!b)throw std::runtime_error("Environment clock contract failed");}
struct Memory {
    static inline std::map<Address,std::vector<unsigned char>> cells;
    template<class T>static void put(Address at,T value){const auto* p=reinterpret_cast<const unsigned char*>(&value);cells[at]={p,p+sizeof(value)};}
    bool read(Address at,void* out,std::size_t n){SetLastError(99);auto i=cells.find(at);if(i==cells.end()||i->second.size()!=n)return false;std::memcpy(out,i->second.data(),n);return true;}
};
Address image_base=0x140000000;
std::atomic<float> world_weather_factor{360};
bool seated=true,held=true;
bool speed_seated(){SetLastError(99);return seated;}
SHORT WINAPI key(int){SetLastError(99);return held?SHORT(0x8000):0;}
auto real_key=&key;
bool code(Address,const char*){return false;}
void emit(const char*){}
namespace campfire_native { std::atomic<Address> observed_actor{}; }
#include "sequence_environment_speed.inl"
extern "C" {
void environment_fixture(Address,float);void environment_fixture_point();
void wind_fixture(Address,float);void wind_fixture_point();
void water_fixture(Address,float);void water_fixture_point();
}
int main(){
    namespace e=meditation::environment_speed;
    check(e::delta(.02f,true)==.16f&&e::delta(.02f,false)==.02f&&e::delta(0,true)==0);
    check(e::delta(-1,true)==-1&&e::delta(.3f,true)==.3f&&std::isnan(e::delta(NAN,true)));
    for(unsigned kind=0;kind<3;++kind){
        safetyhook::Context c{};std::memset(&c,0x2d,sizeof(c));c.xmm0.f32[0]=.02f;c.xmm1.f32[0]=kind==2?100.f:.02f;c.xmm2.f32[0]=.02f;
        const auto before=c;check(e::adjust(c,kind,false)==0&&std::memcmp(&c,&before,sizeof(c))==0);
        check(e::adjust(c,kind,true)>.139f);
        if(kind==0)c.xmm0=before.xmm0;else c.xmm1=before.xmm1;
        check(std::memcmp(&c,&before,sizeof(c))==0); // One scalar lane only; flags, raw dt and every other register unchanged.
    }
    std::array<float,256> env{};const Address self=reinterpret_cast<Address>(env.data()),engine=0x200000;
    Memory::put(image_base+0x6b52ff0,engine);Memory::put(engine,image_base+0x5c355c8);Memory::put(engine+0x68,self);Memory::put(self,image_base+0x5c04768);
    auto clock=safetyhook::MidHook::create(&environment_fixture_point,&environment_clock_step);check(bool(clock));
    auto wind=safetyhook::MidHook::create(&wind_fixture_point,&environment_wind_step);check(bool(wind));
    auto water=safetyhook::MidHook::create(&water_fixture_point,&environment_water_step);check(bool(water));
    environment_speed_enabled=true;
    auto invoke=[&](float expected){
        env[0x248/4]=10;env[0x254/4]=77;env[0x3c0/4]=20;std::array<float,2> pool{30,77};
        SetLastError(17);const auto csr=_mm_getcsr();environment_fixture(self,.02f);
        check(GetLastError()==17&&_mm_getcsr()==csr&&std::abs(env[0x248/4]-(10+expected))<.00001f&&env[0x254/4]==.02f);
        SetLastError(17);wind_fixture(self,.02f);check(GetLastError()==17&&std::abs(env[0x3c0/4]-(20+expected))<.00001f);
        SetLastError(17);water_fixture(reinterpret_cast<Address>(pool.data()),.02f);check(GetLastError()==17&&std::abs(pool[0]-(30+expected))<.00001f&&pool[1]==.02f);
    };
    for(unsigned i=0;i<1000;++i){held=i%2;invoke(held?.16f:.02f);}
    campfire_native::observed_actor.store(0x123456);held=true;invoke(.16f);campfire_native::observed_actor.store(0);
    held=true;seated=false;invoke(.02f);seated=true;
    world_weather_factor=0;invoke(.02f);world_weather_factor=360;
    environment_speed_enabled=false;invoke(.02f);environment_speed_enabled=true;
    Memory::put(engine+0x68,Address(0));invoke(.02f);Memory::put(engine+0x68,self);
    check(!environment_speed_install());
    check(bool(clock->disable())&&bool(wind->disable())&&bool(water->disable()));
    invoke(.02f);
    std::cout<<"PASS 3 real mid-hook/trampoline paths: 1000 1x/8x cycles; existing campfire allows scene/wind/water 8x; one scalar lane only, original frame dt unchanged, exact environment ownership, release/stale gate/disabled/day failure, LastError and MXCSR, clean independent hook removal\n";
}
