#pragma once
#include "native_clip_clock.hpp"
#include <atomic>

namespace meditation::native {
using ClockAdvance=std::uintptr_t(*)(std::uintptr_t,float,float,std::uintptr_t,std::uintptr_t);

// Direct receiver of verified 2D99510, not a later lookup through a holder.
// Original native update still runs exactly once, with all five arguments.
template<class Memory> bool read_advance_sample(Memory& m,std::uintptr_t base,std::uintptr_t clock,
        std::uintptr_t expected_player,ClipClockSample& out){
    using Address=std::uintptr_t;
    Address table{},owner{},player{},callback{};std::uint8_t inactive{};
    auto ptr=[&](Address at,Address& value){return at>=0x10000&&at<0x800000000000ULL-8
        &&m.read(at,&value,8)&&value>=0x10000&&value<0x800000000000ULL;};
    if(!ptr(clock,table)||table!=base+0x5b628b0||!ptr(clock+0x18,owner)
        ||!ptr(owner+0x40,player)||player!=expected_player||!ptr(owner+0x48,callback)
        ||callback!=base+0x2e87b90||!m.read(player+0x15,&inactive,1)||inactive)return false;
    std::array<std::uint8_t,0xc2> raw{},again{};
    if(!m.read(clock+0x50,raw.data(),raw.size())||!m.read(clock+0x50,again.data(),again.size())
        ||raw!=again)return false;
    Address repeated{};
    if(!ptr(clock+0x18,repeated)||repeated!=owner||!ptr(owner+0x40,repeated)||repeated!=player)return false;
    Request98 request{};std::memcpy(&request,raw.data(),sizeof(request));
    ClipClockSample s{};s.clock=clock;s.player=player;s.channel=request.channel;
    s.id=request.record_id;s.key=request.clip.name_key;
    s.name_space=Address(request.clip.name_space);s.resource=Address(request.clip.resource);
    std::memcpy(&s.end,raw.data()+0xa0,4);std::memcpy(&s.previous,raw.data()+0xac,4);std::memcpy(&s.current,raw.data()+0xb0,4);
    s.wrap=raw[0x41];s.boundary_flag=raw[0xc1];out=s;return true;
}
inline bool crossed_finite_boundary(const ClipClockSample& before,const ClipClockSample& after,
        const ClipClockExpectation& expected,std::uintptr_t notify,float a,float b){
    if(!(notify&0xff)||!std::isfinite(a)||!std::isfinite(b)||a<0||b<0||(a==0&&b==0)
        ||!matches_clock(before,expected)||!matches_clock(after,expected)||before.clock!=after.clock
        ||!std::isfinite(before.current)||!std::isfinite(before.previous)
        ||!std::isfinite(after.current)||!std::isfinite(after.previous)||!std::isfinite(expected.end)
        ||expected.end<=0||before.wrap||after.wrap||before.boundary_flag||after.boundary_flag)return false;
    return before.current>=0&&before.current>=before.previous&&before.current<before.end
        &&after.current>=after.end&&after.current>=after.previous&&after.previous>=before.current;
}
template<class Read,class Deliver> std::uintptr_t probe_advance(ClockAdvance original,Read&& read,Deliver&& deliver,
        const ClipClockExpectation& expected,std::uintptr_t clock,float a,float b,std::uintptr_t notify,std::uintptr_t output){
    ClipClockSample before{},after{};
    const bool valid=read(clock,before)&&matches_clock(before,expected);
    const auto result=original(clock,a,b,notify,output);
    if(valid&&read(clock,after)&&crossed_finite_boundary(before,after,expected,notify,a,b))deliver(before,after);
    return result;
}
// Single generation only. Configuration is immutable after release publication.
// The animation thread reports facts; it never submits the next body request.
struct BoundaryWatch {
    enum State:unsigned {unused,watching,completing,finished,cancelled};
    std::atomic<unsigned> state{unused};
    std::atomic_flag busy=ATOMIC_FLAG_INIT;
    ClipClockSample installed{};
    ClipClockExpectation expected{};
    std::uint64_t returned_at{};
    bool arm(const ClipClockSample& sample){
        if(state.load(std::memory_order_acquire)!=unused||sample.id==0xffffffffu||sample.channel<0||sample.channel>1)return false;
        installed=sample;expected={sample.player,sample.name_space,sample.resource,sample.id,sample.key,sample.channel,sample.end};
        state.store(watching,std::memory_order_release);return true;
    }
    bool matches(std::uintptr_t clock)const{return state.load(std::memory_order_acquire)==watching&&installed.clock==clock;}
    bool finish(std::uint64_t tick){unsigned old=watching;
        if(!state.compare_exchange_strong(old,completing,std::memory_order_acq_rel))return false;
        returned_at=tick;state.store(finished,std::memory_order_release);return true;}
    void cancel(){unsigned old=watching;state.compare_exchange_strong(old,cancelled,std::memory_order_acq_rel);}
};
} // namespace meditation::native
