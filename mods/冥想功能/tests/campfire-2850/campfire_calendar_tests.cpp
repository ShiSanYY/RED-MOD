#ifdef NDEBUG
#undef NDEBUG
#endif
#include "campfire_calendar.hpp"
#include <unordered_map>
#include <cassert>
#include <cstdio>
struct Memory {
    std::unordered_map<std::uintptr_t,unsigned char> bytes;
    template<class T> void put(std::uintptr_t at,T v){auto* p=reinterpret_cast<unsigned char*>(&v);for(unsigned i=0;i<sizeof(v);++i)bytes[at+i]=p[i];}
    bool read(std::uintptr_t at,void* out,std::size_t n){auto* p=static_cast<unsigned char*>(out);for(unsigned i=0;i<n;++i){auto it=bytes.find(at+i);if(it==bytes.end())return false;p[i]=it->second;}return true;}
};
int main(){
    using A=std::uintptr_t;constexpr A base=0x10000000,h=0x20000,m=0x22000,u=0x24000,a=0x26000,w=0x28000,rh=0x2a000,r=0x2c000,t=0x2e000,c=0x30000;
    Memory mem;mem.put(base+0x6c2dd58,h);mem.put(h+8,m);mem.put(m+0x58,u);mem.put(u,base+0x54a6bb0);mem.put(u+0xd8,a);mem.put(a,base+0x54778f8);
    mem.put(base+0x6c2d9f0,w);mem.put(w+0xc8,rh);mem.put(rh,r);mem.put(r,base+0x54ade68);mem.put(r+0x17c,std::uint8_t{0});mem.put(r+0x2b2,std::uint16_t{65535});
    mem.put(a+0x68,t);mem.put(t+0x1a0,c);mem.put(c,base+0x54b0220);mem.put(c+8,a);
    mem.put(base+0x6b52eb8,std::uint64_t{0});mem.put(base+0x6b52ec0,std::uint64_t{1000});mem.put(base+0x6c2dc98,std::int64_t{0});
    meditation::day_clock::Stamp stamp{25,23,0,0,0,0,0,12,1000};mem.put(base+0x6935d48,stamp);
    std::uint64_t time{};assert(meditation::campfire::calendar(mem,base,time));const auto born=time;
    stamp.day=26;stamp.hour=2;mem.put(base+0x6935d48,stamp);assert(meditation::campfire::calendar(mem,base,time));assert(time-born==3*3600000);
    stamp.hour=23;mem.put(base+0x6935d48,stamp);assert(meditation::campfire::calendar(mem,base,time));assert(time-born==86400000);
    mem.put(r+0x17c,std::uint8_t{1});assert(!meditation::campfire::calendar(mem,base,time));mem.put(r+0x17c,std::uint8_t{0});
    mem.put(c+8,A{0x40000});assert(!meditation::campfire::calendar(mem,base,time));
    std::puts("PASS: validated native calendar; 3h wait across midnight retained, 24 displayed hours measured across night scaling; frozen field and changed owner rejected");
}
