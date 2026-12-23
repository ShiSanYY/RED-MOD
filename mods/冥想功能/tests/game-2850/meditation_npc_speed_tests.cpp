#include "meditation_npc_speed.hpp"
#include <map>
#include <vector>
#include <iostream>
#include <stdexcept>
using A=std::uintptr_t;
void check(bool ok){if(!ok)throw std::runtime_error("NPC speed contract failed");}
struct Memory {
    std::map<A,std::vector<unsigned char>> cells;
    template<class T>void put(A at,T value){const auto* p=reinterpret_cast<const unsigned char*>(&value);cells[at]={p,p+sizeof(value)};}
    bool read(A at,void* out,std::size_t n){auto i=cells.find(at);if(i==cells.end()||i->second.size()!=n)return false;std::memcpy(out,i->second.data(),n);return true;}
};
extern "C" {
void npc_test_native();
void npc_test_clobber();
void npc_test_capture(void*,A,void*);
float meditation_npc_scale_thunk(A);
void* meditation_npc_original=reinterpret_cast<void*>(&npc_test_native);
unsigned npc_test_native_calls{};
bool test_active{};A test_actor{};
float meditation_npc_adjust(A actor,float original){test_actor=actor;npc_test_clobber();return meditation::npc_speed::scale(original,test_active);}
}
int main(){
    namespace n=meditation::npc_speed;
    check(n::scale(1,true)==n::factor&&n::scale(.5f,true)==n::factor*.5f&&n::scale(0,true)==0);
    check(n::scale(1,false)==1&&n::scale(-1,true)==-1&&n::scale(3,true)==3);
    check(std::isnan(n::scale(NAN,true))&&std::isinf(n::scale(INFINITY,true)));
    Memory m;const A base=0x140000000,player=0x100000,actor=0x200000,table=0x300000,control=0x400000,meta=0x500000;
    m.put(actor,base+0x5477468);m.put(actor+0xa0,A(0));m.put(actor+0x88,meta);m.put(meta+1,std::uint8_t(3));
    m.put(actor+0x68,table);m.put(table+0x40,control);m.put(control,base+0x54a6620);m.put(control+8,actor);
    const A transform=0x600000,ptable=0x700000,ptransform=0x800000;
    m.put(table+0x1a0,transform);m.put(transform,base+0x54b0220);
    m.put(player+0x68,ptable);m.put(ptable+0x1a0,ptransform);m.put(ptransform,base+0x54b0220);
    std::array<std::uint8_t,44> raw{};m.put(transform+0x98,raw);m.put(ptransform+0x98,raw);
    check(n::eligible(m,base,actor,player));check(!n::eligible(m,base,player,player));check(!n::eligible(m,base,actor,0));
    for(unsigned category=0;category<10;++category){m.put(meta+1,std::uint8_t(category));check(n::eligible(m,base,actor,player)==(category==3||category==6));}
    m.put(meta+1,std::uint8_t(6));m.put(actor+0xa0,A(0x999999));check(!n::eligible(m,base,actor,player));
    m.put(actor+0xa0,A(0));m.put(actor,base+0x54778f8);check(!n::eligible(m,base,actor,player));m.put(actor,base+0x5477468);
    float distance=100.f;std::memcpy(raw.data()+0x1c,&distance,4);m.put(transform+0x98,raw);check(n::eligible(m,base,actor,player));
    distance=100.1f;std::memcpy(raw.data()+0x1c,&distance,4);m.put(transform+0x98,raw);check(!n::eligible(m,base,actor,player));
    raw={};std::int16_t tile=1;std::memcpy(raw.data()+0x28,&tile,2);m.put(transform+0x98,raw);check(!n::eligible(m,base,actor,player));
    m.put(ptransform+0x98,raw);check(n::eligible(m,base,actor,player));
    m.put(control+8,A(0));check(!n::eligible(m,base,actor,player));
    // Assembly leaf intentionally relies on private R10/R11/SIMD liveness.
    // Compare its entire result with the real wrapper, with a clobbering callback.
    std::array<unsigned char,64+512> expected{},observed{};
    npc_test_capture(reinterpret_cast<void*>(&npc_test_native),actor,expected.data());
    for(unsigned i=0;i<10000;++i){
        test_active=i%2;const auto before=npc_test_native_calls;
        npc_test_capture(reinterpret_cast<void*>(&meditation_npc_scale_thunk),actor,observed.data());
        check(npc_test_native_calls==before+1&&test_actor==actor);
        float result{};std::memcpy(&result,observed.data()+64,4);check(result==(test_active?n::factor:1.f));
        std::memcpy(observed.data()+64,expected.data()+64,4);check(observed==expected);
    }
    std::cout<<"PASS NPC selection: owners/protagonists/vehicles rejected, radius and world tiles, invalid rates, 10000 native leaf calls with full GPR/flags/256-bit SIMD preservation and immediate 1x/"<<n::factor<<"x alternation\n";
}
