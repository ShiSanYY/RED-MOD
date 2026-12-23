#pragma once
#include "sequence_lifecycle_observer.hpp"

namespace meditation::sequence_completion {
using Address=std::uintptr_t;
using Dispatch=Address(*)(Address,Address,Address,Address);
struct Record {
    meditation::sequence_lifecycle::Record context{};
    Address player{},callback{},event_address{};
    std::array<std::uint8_t,8*0x20> listeners{};
    std::uint32_t listener_count{},player_id{},after_player_id{};
    std::int32_t frame{},end_frame{};
    std::uint8_t state{},at_end{},loop{},waiting{},after_state{},after_active{};
    bool player_after_read{};
};

// The caller passes &player as RDX and player+150 as RCX. The accepted call
// is exclusively the root-player terminal branch, after its final-frame work.
template<class Memory> bool eligible(Memory& m,Address base,Address caller,
                                      Address event_address,Address argument,Record& out) noexcept {
    if(caller!=base+0x33e2138 || event_address<0x10150)return false;
    Address value{},parent{},storage{};out.player=event_address-0x150;out.event_address=event_address;
    auto p=[&](Address at,Address& to){return m.read(at,&to,8);};
    if(!p(argument,value)||value!=out.player||!p(out.player,value)||value!=base+0x5b57f20
        ||!p(out.player+0x98,parent)||parent
        ||!p(out.player+0x1f8,out.callback)
        ||!meditation::sequence_lifecycle::stage(m,base,out.callback,out.context)
        ||!m.read(out.player+0x1d8,&out.player_id,4)||out.player_id!=out.context.sequence_id
        ||!m.read(out.player+0xdc,&out.state,1)||out.state!=3
        ||!m.read(out.player+0xea,&out.at_end,1)
        ||!m.read(out.player+0xe6,&out.loop,1)||!m.read(out.player+0xe9,&out.waiting,1)
        ||!m.read(out.player+0xc0,&out.frame,4)||!m.read(out.player+0x4c,&out.end_frame,4)
        ||!m.read(event_address+8,&out.listener_count,4)||out.listener_count>8
        ||!p(event_address,storage))return false;
    if(out.listener_count&&!m.read(storage,out.listeners.data(),out.listener_count*0x20))return false;
    // Capture unexpected terminal flags too, instead of labeling all dispatches
    // as natural completion. Ownership and identity must nevertheless match.
    return p(out.player+0x1f8,value)&&value==out.callback&&p(argument,value)&&value==out.player;
}
template<class Memory> void after(Memory& m,Address base,Record& out) noexcept {
    meditation::sequence_lifecycle::after(m,base,out.context);
    Address value{},key{};
    if(!m.read(out.player,&value,8)||value!=base+0x5b57f20
        ||!m.read(out.player+0x1f8,&value,8)||value!=out.callback
        ||!m.read(out.context.stage,&value,8)||value!=base+0x5479528
        ||!m.read(out.context.stage+0x30,&key,8)||key!=out.context.stage_key
        ||!m.read(out.player+0x1d8,&out.after_player_id,4)
        ||(out.after_player_id!=out.player_id&&out.after_player_id!=0xffffffffu))return;
    out.player_after_read=m.read(out.player+0xdc,&out.after_state,1)
        &&m.read(out.player+0x1d1,&out.after_active,1);
}
} // namespace meditation::sequence_completion
