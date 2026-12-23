#define SEQUENCE_REPEATABLE
#include "shared_entry.hpp"
#include "meditation_leaf_filter.hpp"
#include "repeatable_runtime.hpp"
#include "safetyhook.hpp"
#include <windows.h>
#include <xmmintrin.h>
#include <map>
#include <vector>
#include <cstring>
#include <cstdio>
#include <stdexcept>
#include <iostream>
using Address=std::uintptr_t;
struct Memory {
    static inline std::map<Address,unsigned char> bytes;
    bool read(Address at,void* out,std::size_t n){
        for(std::size_t i=0;i<n;++i){auto p=bytes.find(at+i);if(p==bytes.end())return false;static_cast<unsigned char*>(out)[i]=p->second;}
        return true;
    }
    template<class T> static void put(Address at,const T& value){
        auto p=reinterpret_cast<const unsigned char*>(&value);for(std::size_t i=0;i<sizeof(value);++i)bytes[at+i]=p[i];
    }
};
Address image_base=0x140000000;
struct {Address actor;DWORD thread;} owned{};
std::atomic<unsigned> owned_key{};
meditation::SharedEntry gate;
enum class SitPhase {idle,playing,complete};
std::atomic<SitPhase> sit_phase{SitPhase::complete};
meditation::repeatable::Callbacks cycle_callbacks;
bool code(Address,const char*){return false;}
void emit(const char*){}
#include "sequence_leaf_filter.inl"
void check(bool value){if(!value)throw std::runtime_error("Leaf filter regression");}
int main(){
    using meditation::leaf_filter::target;
    check(target("cdfx_tongbei_exp_e__cast2.action.effect"));
    check(target("cdfx_tongbei_exp_e__charactereffect_01.action.effect"));
    check(!target("fx_buff_aura_a__meditation1"));check(!target("fx_buff_aura_a__meditation2"));
    for(auto name:{"", "fx_buff_aura_a__meditation10", "fx_buff_aura_a__meditation1_other",
                   "effect/texture/cdfx_bg_leaf_oak01a_ksh_1bit.dds", "fx_campfire", "leaf"})check(!target(name));
    const Address actor=0x100000,table=0x200000,component=0x300000,chars=0x400000;
    Memory::put(image_base+0x6c2d9f0,Address(0x500000));Memory::put(0x500030,Address(0x600000));
    Memory::put(0x600058,Address(0x700000));Memory::put(0x7000d8,actor);
    Memory::put(actor+0x68,table);Memory::put(table+0x60,component);Memory::put(component+8,actor);
    const char name[]="cdfx_tongbei_exp_e__cast2.action.effect";Memory::put(chars,name);
    owned={actor,GetCurrentThreadId()};owned_key.store(1);
    safetyhook::Context c{};c.rdi=component;c.r9=chars;c.r8=0x112233;c.rax=0x9988;c.rflags=0x246;
    const auto before=Memory::bytes;
    SetLastError(123);leaf_filter_adjust(c);
    check(c.r9==0&&c.rdi==component&&c.r8==0x112233&&c.rax==0x9988&&c.rflags==0x246);
    check(Memory::bytes==before&&GetLastError()==123&&leaf_filter_suppressed.load()==1);
    auto refused=[&]{c.r9=chars;leaf_filter_adjust(c);check(c.r9==chars&&leaf_filter_suppressed.load()==1);};
    owned_key.store(0);refused();
    check(gate.request(meditation::Entry::direct_sit,1,0));refused();
    check(gate.take(1)==1);c.r9=chars;leaf_filter_adjust(c);check(c.r9==0&&leaf_filter_suppressed.load()==2);
    leaf_filter_suppressed.store(1);check(gate.finish_cycle());refused();
    check(gate.request(meditation::Entry::action,2,2));check(gate.take(3)==2);refused();check(gate.finish_cycle());
    owned_key.store(1);
    sit_phase.store(SitPhase::playing);refused();sit_phase.store(SitPhase::complete);
    owned.thread=0;refused();owned.thread=GetCurrentThreadId();
    owned.actor=actor+1;refused();owned.actor=actor;
    Memory::put(component+8,actor+1);refused();Memory::put(component+8,actor);
    Memory::put(table+0x60,component+1);refused();Memory::put(table+0x60,component);
    Memory::bytes.erase(chars+5);refused();Memory::put(chars,name);
    check(cycle_callbacks.close());refused();cycle_callbacks.open();
    std::cout<<"PASS actual leaf callback: exact names, foreign actors/components, missing reads, cycle/thread/reset gates, unchanged request/registers and LastError\n";
}
