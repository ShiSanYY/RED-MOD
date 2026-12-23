#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "meditation_weather.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <map>
#include <vector>
#include <optional>
#include <cstdio>
#include <stdexcept>
#include <iostream>
using Address=std::uintptr_t;
void check(bool b){if(!b)throw std::runtime_error("weather native adapter failed");}
struct Memory{
    static inline std::map<Address,std::vector<unsigned char>> cells;
    template<class T>static void put(Address at,T value){auto* p=reinterpret_cast<unsigned char*>(&value);cells[at]={p,p+sizeof(value)};}
    bool read(Address at,void* out,std::size_t n){auto i=cells.find(at);if(i==cells.end()||i->second.size()!=n)return false;std::memcpy(out,i->second.data(),n);SetLastError(99);return true;}
};
Address image_base=0x140000000;std::atomic<float> world_weather_factor{360};
bool seated=true,held=true;
bool speed_seated(){SetLastError(99);return seated;}
SHORT WINAPI key(int){SetLastError(99);return held?SHORT(0x8000):0;}
auto real_key=&key;
bool code(Address,const char*){return false;}
void emit(const char*){}
#include "sequence_weather.inl"
unsigned calls{};Address seen{};float delta_seen{};DWORD thread_seen{};
__attribute__((noinline)) void original_fixture(Address self,float dt){
    check(GetLastError()==17);++calls;seen=self;delta_seen=dt;thread_seen=GetCurrentThreadId();SetLastError(23);
}
int main(){
    const Address engine=0x200000,env=0x300000,manager=0x400000;
    Memory::put(image_base+0x6b52ff0,engine);Memory::put(engine,image_base+0x5c355c8);Memory::put(engine+0x68,env);
    Memory::put(env,image_base+0x5c04768);Memory::put(env+0xee0,manager);Memory::put(manager,image_base+0x5c34ff8);
    Memory::put(manager+0xe8,env);Memory::put(manager+0x31,std::uint8_t(0));
    auto hook=safetyhook::InlineHook::create(&original_fixture,&weather_manager_tick,safetyhook::InlineHook::StartDisabled);check(bool(hook));
    weather_original[0].store(hook->original<WeatherTick>());check(bool(hook->enable()));weather_enabled.store(true);
    auto invoke=[&](Address self,float dt,float expected){const auto before=calls;SetLastError(17);original_fixture(self,dt);
        check(calls==before+1&&seen==self&&thread_seen==GetCurrentThreadId()&&GetLastError()==23);
        check((std::isnan(expected)&&std::isnan(delta_seen))||std::abs(delta_seen-expected)<0.0001f);};
    invoke(manager,.02f,7.2f);
    seated=false;invoke(manager,.02f,.02f);seated=true;
    held=false;invoke(manager,.02f,.02f);held=true;
    invoke(manager,.3f,.3f);invoke(manager,NAN,NAN);invoke(manager+8,.02f,.02f);
    Memory::put(manager+0x31,std::uint8_t(1));invoke(manager,.02f,.02f);Memory::put(manager+0x31,std::uint8_t(0));
    world_weather_factor.store(0);invoke(manager,.02f,.02f);world_weather_factor.store(360);
    weather_enabled.store(false);invoke(manager,.02f,.02f);
    check(weather_stats[0].scaled.load()==1);check(bool(hook->disable()));
#ifdef SEQUENCE_WEATHER_NATIVE
    auto climate_hook=safetyhook::InlineHook::create(&original_fixture,&weather_climate_tick,safetyhook::InlineHook::StartDisabled);check(bool(climate_hook));
    weather_original[3].store(climate_hook->original<WeatherTick>());check(bool(climate_hook->enable()));weather_enabled.store(true);
    invoke(manager,.02f,7.2f);world_weather_factor.store(180);invoke(manager,.02f,3.6f);
    held=false;invoke(manager,.02f,.02f);held=true;
    seated=false;invoke(manager,.02f,.02f);seated=true;
    invoke(manager+8,.02f,.02f);invoke(manager,0,0);invoke(manager,NAN,NAN);
    Memory::put(manager+0x31,std::uint8_t(1));invoke(manager,.02f,.02f);Memory::put(manager+0x31,std::uint8_t(0));
    Memory::put(manager+0xe8,Address(0x999999));invoke(manager,.02f,.02f);Memory::put(manager+0xe8,env);
    world_weather_factor.store(0);invoke(manager,.02f,.02f);
    check(weather_stats[3].scaled.load()==2);check(bool(climate_hook->disable()));
    std::cout<<"PASS additional climate/cloud native entry: one call, day/night scaling, cancellation and ownership guards\n";
#endif
    std::cout<<"PASS actual weather wrapper and inline trampoline: one original call; float ABI, receiver, caller thread, LastError; release, stale gate, manual weather, foreign receiver and invalid delta pass through\n";
}
