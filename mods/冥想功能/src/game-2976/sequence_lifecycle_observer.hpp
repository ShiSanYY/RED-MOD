#pragma once
#include "sequence_observer.hpp"
#include "sequence_request.hpp"

namespace meditation::sequence_lifecycle {
using Address=std::uintptr_t;
using Tick=void(*)(Address,float,float);
using End=Address(*)(Address,Address,Address,Address);
struct Record {
    std::uint64_t serial{},tick{},stage_key{};
    std::uint32_t thread{},sequence_id{};
    Address caller{},system{},actor{},manager{},stage{};
    float delta1{},delta2{};
    std::array<char,48> name{};
    std::uint8_t before_28b{},after_28b{},before_441{},after_441{};
    bool end{},after_read{};
};
template<class Memory> bool current(Memory& m,Address base,Record& out) noexcept {
    Address world{},actors{},user{},table{},component{},value{};
    auto p=[&](Address at,Address& to){return m.read(at,&to,8);};
    if(!p(base+0x6d69190,world)||!p(world+0x30,actors)||!p(actors+0x58,user)
        ||!p(user+0xd8,out.actor)||!p(out.actor,value)||value!=base+0x5585c40
        ||!p(out.actor+0x68,table)||!p(table+21*8,component)
        ||!p(component,value)||value!=base+0x55c3ee8||!p(component+0x18,out.manager)
        ||!p(out.manager,value)||value!=base+0x55c9720
        ||!p(out.manager+0x18,value)||value!=out.actor) return false;
    Address root{};
    if(!p(base+0x6d691e0,root)||!p(root+0x120,out.system)
        ||!p(out.system,value)||value!=base+0x5c82430) return false;
    return p(user+0xd8,value)&&value==out.actor&&p(component+0x18,value)&&value==out.manager
        &&p(base+0x6d69190,value)&&value==world&&p(root+0x120,value)&&value==out.system;
}
template<class Memory> bool stage(Memory& m,Address base,Address callback,Record& out,bool require_player_id=true) noexcept {
    if(callback<0x10290 || !current(m,base,out)) return false;
    Address value{},definition{},chars{};out.stage=callback-0x290;
    auto p=[&](Address at,Address& to){return m.read(at,&to,8);};
    std::uint8_t invalid{},types[2]{};
    if(!p(callback,value)||value!=base+0x558bfb0||!p(out.stage,value)||value!=base+0x558bd80
        ||!p(out.stage+0x28,value)||value!=out.manager
        ||!m.read(out.stage+0x15,&invalid,1)||invalid
        ||!m.read(out.stage+0x60,types,2)||types[0]!=8||types[1]!=4
        ||!p(out.stage+0x48,definition)||!p(definition+0x1b8,chars)
        ||!m.read(chars,out.name.data(),out.name.size())) return false;
    const auto zero=std::memchr(out.name.data(),0,out.name.size());
    if(!zero||!meditation::sequence_request::known_dance_name(
        {out.name.data(),std::size_t(static_cast<const char*>(zero)-out.name.data())})) return false;
    if(!p(out.stage+0x30,out.stage_key)||!m.read(out.stage+0x298,&out.sequence_id,4)
        ||(require_player_id&&out.sequence_id==0xffffffffu)
        ||!m.read(out.stage+0x28b,&out.before_28b,1)||!m.read(out.stage+0x441,&out.before_441,1))return false;
    return p(out.stage+0x28,value)&&value==out.manager&&p(out.stage+0x48,value)&&value==definition;
}
template<class Memory> void after(Memory& m,Address base,Record& out) noexcept {
    Address value{},key{};std::uint32_t id{};
    if(!m.read(out.stage,&value,8)||value!=base+0x558bd80
        ||!m.read(out.stage+0x30,&key,8)||key!=out.stage_key
        ||!m.read(out.stage+0x298,&id,4)||id!=out.sequence_id) return;
    out.after_read=m.read(out.stage+0x28b,&out.after_28b,1)&&m.read(out.stage+0x441,&out.after_441,1);
}
} // namespace meditation::sequence_lifecycle
