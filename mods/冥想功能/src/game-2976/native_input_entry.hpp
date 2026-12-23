#pragma once
#include <array>
#include <cstdint>
namespace meditation::native_input {
using Address=std::uintptr_t;
inline constexpr std::uint32_t meditation_key=0x6eba5b5a;
using Entry=void(*)(Address,std::uint32_t,std::uint32_t);
struct Context {Address actor{},table{},component{},equipment{}; std::uint8_t equipment_flag{};};
// A fresh actor is supplied by the existing verified game-update context reader.
template<class Memory> bool inspect(Memory& m,Address base,Address actor,Context& out){
    Context c{};c.actor=actor;Address v{};std::uint32_t key{};
    auto p=[&](Address at,Address& value){return m.read(at,&value,8);};
    if(!p(actor,v)||v!=base+0x5585c40||!p(actor+0x68,c.table)
        ||!p(c.table+0xb0,c.component)||!p(c.component,v)||v!=base+0x55bee78
        ||!p(c.component+8,v)||v!=actor||!m.read(c.component+0x148,&key,4)||key
        ||!p(c.table+0x38,c.equipment)||!p(c.equipment,v)||v!=base+0x55bcc38
        ||!p(c.equipment+8,v)||v!=actor||!m.read(c.equipment+0x22a,&c.equipment_flag,1)
        ||c.equipment_flag!=0||!p(base+0x5585c40+0x3c8,v)||v!=base+0x5082f0
        ||!p(base+0x5585c40+0x400,v)||v!=base+0x50c820)return false;
    if(!p(actor+0x68,v)||v!=c.table||!p(c.table+0xb0,v)||v!=c.component
        ||!p(c.table+0x38,v)||v!=c.equipment||!p(c.component+8,v)||v!=actor
        ||!m.read(c.component+0x148,&key,4)||key)return false;
    out=c;return true;
}
inline void submit(Entry entry,const Context& context){entry(context.component,0,meditation_key);}
}
