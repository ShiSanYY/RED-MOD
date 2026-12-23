#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "meditation_npc_speed.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <map>
#include <vector>
#include <cstdio>
#include <iostream>
#include <stdexcept>
using Address=std::uintptr_t;
void check(bool b){if(!b)throw std::runtime_error("NPC adapter gate failed");}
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
#include "sequence_npc_speed.inl"
int main(){
    const Address world=0x100000,manager=0x200000,user=0x300000,player=0x400000,actor=0x500000;
    const Address table=0x600000,control=0x700000,meta=0x800000,transform=0x900000,ptable=0xa00000,ptransform=0xb00000;
    Memory::put(image_base+0x6c2d9f0,world);Memory::put(world+0x30,manager);Memory::put(manager+0x58,user);Memory::put(user+0xd8,player);
    Memory::put(actor,image_base+0x5477468);Memory::put(actor+0xa0,Address(0));Memory::put(actor+0x88,meta);Memory::put(meta+1,std::uint8_t(3));
    Memory::put(actor+0x68,table);Memory::put(table+0x40,control);Memory::put(control,image_base+0x54a6620);Memory::put(control+8,actor);
    Memory::put(table+0x1a0,transform);Memory::put(transform,image_base+0x54b0220);
    Memory::put(player+0x68,ptable);Memory::put(ptable+0x1a0,ptransform);Memory::put(ptransform,image_base+0x54b0220);
    std::array<std::uint8_t,44> raw{};Memory::put(transform+0x98,raw);Memory::put(ptransform+0x98,raw);
    auto invoke=[&](Address who,float expected){SetLastError(17);check(meditation_npc_adjust(who,1)==expected);check(GetLastError()==17);};
    const auto factor=meditation::npc_speed::factor;
    npc_enabled=true;invoke(actor,factor);invoke(player,1);
    held=false;invoke(actor,1);held=true;invoke(actor,factor);
    seated=false;invoke(actor,1);seated=true;
    world_weather_factor=0;invoke(actor,1);world_weather_factor=360;
    npc_enabled=false;invoke(actor,1);npc_enabled=true;
    Memory::put(actor+0xa0,user);invoke(actor,1);Memory::put(actor+0xa0,Address(0));invoke(actor,factor);
    Memory::put(control+8,player);invoke(actor,1);Memory::put(control+8,actor);
    Memory::put(user+0xd8,Address(0));invoke(actor,1);Memory::put(user+0xd8,player);
    check(!npc_install()); // Bad code never installs a hook.
    check(npc_scaled.load()==3);
    std::cout<<"PASS actual NPC adapter: release, unavailable seated gate, disabled, failed day advancement, player/owner/replaced control and missing player pass through; LastError preserved; invalid code refuses hooks\n";
}
