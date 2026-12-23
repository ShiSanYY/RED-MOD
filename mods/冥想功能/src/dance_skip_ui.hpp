#pragma once
#include "sequence_menu_return.hpp"
namespace meditation::dance_skip_ui {
using Address=std::uintptr_t;
using Emit=void(*)(Address,std::uint32_t,Address,Address,Address,Address);
template<class Memory> bool text_is(Memory& m,Address value,std::string_view expected){
    Address storage{},chars{};std::array<char,64> text{};
    return expected.size()<text.size()&&m.read(value,&storage,8)&&m.read(storage,&chars,8)
        &&m.read(chars,text.data(),expected.size()+1)
        &&std::string_view(text.data(),expected.size())==expected&&text[expected.size()]==0;
}
template<class Memory> bool suppress(Memory& m,Address base,std::uint64_t key,
    const sequence_lifecycle::Record& owned,Address caller,Address event,std::uint32_t actor,
    Address panel,Address selector,Address stage_id){
    if(!key||caller!=base+0x57685e)return false;
    Address received{},root{},service{},value{};std::uint32_t actor_key{};
    sequence_lifecycle::Record fresh{};
    return m.read(stage_id,&received,8)&&received==key
        &&sequence_menu_return::owned_stage(m,base,owned.stage,key,owned,fresh)
        &&m.read(owned.actor+0x60,&actor_key,4)&&actor_key==actor
        &&m.read(base+0x6c297b0,&root,8)&&m.read(root+0x28,&service,8)
        &&m.read(service+0x9a0,&value,8)&&value==event
        &&m.read(event,&value,8)&&value==base+0x5497390
        &&text_is(m,panel,"KeyGuidePanel")&&text_is(m,selector,"selector-stagechart-selection");
}
}
