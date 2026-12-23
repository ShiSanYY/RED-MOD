#pragma once
#include <array>
#include <cstdint>
#include <string_view>
namespace meditation::leaf_filter {
using Address=std::uintptr_t;
// Exact names observed on the seated player in PID 23828, with leaf textures
// confirmed in current 2850 resources. Earlier meditation* filename guesses
// are deliberately excluded. No substring or shared texture filtering.
inline bool target(std::string_view name){
    return name=="cdfx_tongbei_exp_e__cast2.action.effect"
        ||name=="cdfx_tongbei_exp_e__charactereffect_01.action.effect";
}
template<class Memory> bool matches(Memory& m,Address base,Address component,Address chars,Address expected_actor){
    if(!expected_actor||!component||!chars)return false;
    Address world{},manager{},user{},actor{},table{},effect{},owner{},again{};
    if(!m.read(base+0x6d69190,&world,8)||!m.read(world+0x30,&manager,8)
        ||!m.read(manager+0x58,&user,8)||!m.read(user+0xd8,&actor,8)||actor!=expected_actor
        ||!m.read(actor+0x68,&table,8)||!m.read(table+0x60,&effect,8)||effect!=component
        ||!m.read(component+8,&owner,8)||owner!=actor)return false;
    std::array<char,128> text{};
    for(unsigned i=0;i<text.size();++i){
        if(!m.read(chars+i,&text[i],1))return false;
        if(!text[i])return target(std::string_view(text.data(),i))
            &&m.read(user+0xd8,&again,8)&&again==actor
            &&m.read(actor+0x68,&again,8)&&again==table
            &&m.read(table+0x60,&again,8)&&again==component;
        if(text[i]<32||text[i]>126)return false;
    }
    return false;
}
}
