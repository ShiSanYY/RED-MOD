#include "body_follow.hpp"
#include <map>
#include <vector>
#include <iostream>
#undef NDEBUG
#include <cassert>
struct Memory {
    std::map<std::uintptr_t,std::vector<unsigned char>> bytes;
    bool read(std::uintptr_t a,void* p,std::size_t n){
        auto it=bytes.upper_bound(a);if(it==bytes.begin())return false;--it;
        if(a-it->first+n>it->second.size())return false;
        std::memcpy(p,it->second.data()+a-it->first,n);return true;
    }
    template<class T>void put(std::uintptr_t a,T x){auto& b=bytes[a];b.resize(sizeof(x));std::memcpy(b.data(),&x,sizeof(x));}
    void name(std::uintptr_t wrapper,std::uintptr_t chars,std::string_view s){
        put(wrapper,chars);put(wrapper+8,std::uint32_t(s.size()));put(wrapper+12,meditation::native::name_hash(s));
        bytes[chars]={s.begin(),s.end()};bytes[chars].push_back(0);
    }
};
int main(){
    constexpr std::uintptr_t base=0x140000000,resource=0x100000,ref=0x110000,ns=0x120000,w=0x130000;
    Memory m;m.put(resource,base+0x5a49c88);m.put(resource+0x10,2u);m.put(resource+0x15,std::uint8_t(0));m.put(resource+0x18,w);
    m.name(ns,0x140000,"loweraction/1_pc/1_phm/basic_lower");
    const auto path="character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_move_walkfast_f_ing_00.paa";
    m.name(w,0x150000,path);m.put(ref,base+0x5a523e0);m.put(ref+0x10,3u);m.put(ref+0x15,std::uint8_t(0));
    lantern::Request98 r{};r.channel=1;r.clip={reinterpret_cast<void*>(ns),meditation::native::name_hash(path),0,reinterpret_cast<void*>(resource)};
    r.reference80=reinterpret_cast<void*>(ref);
    auto accepted=[&]{try{lantern::BodyFollow<Memory> f(m,base);return f.binding(r,true);}catch(...){return false;}};
    assert(r.clip.name_key==0xf800ea98);assert(accepted());
    m.put(ref+0x15,std::uint8_t(1));assert(!accepted());m.put(ref+0x15,std::uint8_t(0));
    m.put(ref+0x10,0u);assert(!accepted());m.put(ref+0x10,3u);
    m.put(ref,base+0x5a523e8);assert(!accepted());m.put(ref,base+0x5a523e0);
    r.reference70=reinterpret_cast<void*>(ref);assert(!accepted());r.reference70=nullptr;
    r.reference80=nullptr;assert(accepted());
    const auto turn="character/motion/1_pc/1_phm/cd_phm_basic_00_00_normal_stand_turn_90_l_001.paa";
    m.name(w,0x150000,turn);r.clip.name_key=meditation::native::name_hash(turn);assert(accepted());
    const auto combat="character/motion/1_pc/1_phm/unverified_combat.paa";
    m.name(w,0x150000,combat);r.clip.name_key=meditation::native::name_hash(combat);assert(!accepted());
    std::cout<<"PASS captured f800ea98 movement with live optional reference80; null reference supported; dead/zero-count/foreign-type/unverified reference70 rejected\n";
}
