#pragma once
#include "meditation_day_clock.hpp"

namespace meditation::weather {
using Address=std::uintptr_t;
// Native weather paths only; natural-weather coverage is still under validation.
inline constexpr Address tick_rvas[]={0x3dc50e0,0xcd8e40,0xcdca40
#ifdef SEQUENCE_WEATHER_NATIVE
    ,0x3dc4730 // Climate sampling and native cloud-coordinate integration.
#endif
};
inline constexpr unsigned tick_count=sizeof(tick_rvas)/sizeof(tick_rvas[0]);
inline constexpr Address script_vtables[]={0,0x564cb68,0x564d0e0,0};
inline constexpr const char* prefixes[]={
    "48895c241048896c241848897424205741544155415641574883ec60c5f82974",
    "40574883ec30488bf9488b0d7840fb05c5f829742420c5f828f1488b01ff5060",
    "488bc44889580848897010488978184c8960205541564157488d68a14881ecb0"
#ifdef SEQUENCE_WEATHER_NATIVE
    ,"48895c24105556574883ec50c5f829742440c5f828f1488bf133ed4038693174"
#endif
};

inline float multiplier(std::uint64_t from,std::uint64_t to,double seconds,std::uint16_t rate){
    if(to<=from||to-from>1080000||!std::isfinite(seconds)||seconds<=0||seconds>0.25||!rate||rate>100)return 0;
    const auto elapsed=day_clock::from_visible(to)-day_clock::from_visible(from);
    const double value=double(elapsed)/(1000.0*rate*seconds);
    return std::isfinite(value)&&value>=1&&value<=4321?float(value):0;
}
inline float delta(float original,float factor,bool eligible){
    if(!eligible||!std::isfinite(original)||original<=0||original>0.25f
        ||!std::isfinite(factor)||factor<1||factor>4321)return original;
    return original*factor;
}
template<class Memory> bool receiver(Memory& m,Address base,Address self,unsigned kind){
    if(kind>=tick_count)return false;
    Address engine{},environment{},manager{},vt{},back{},again{};std::uint8_t manual{};
    auto p=[&](Address at,Address& value){return m.read(at,&value,8)&&value>=0x10000&&value<0x800000000000ULL;};
    if(!p(base+0x6c8cec8,engine)||!p(engine,vt)||vt!=base+0x5d51840
        ||!p(engine+0x60,environment)||!p(environment,vt)||vt!=base+0x5d20718
        ||!p(environment+0xf68,manager)||!p(manager,vt)||vt!=base+0x5d51268
        ||!p(manager+0xe8,back)||back!=environment
        ||!m.read(manager+0x31,&manual,1)||manual)return false;
    if(kind==0||kind==3){if(self!=manager)return false;}
    else {
        Address ref{},sub{};
        if(!p(self,vt)||vt!=base+script_vtables[kind]||!p(self+0x18,ref)||!p(ref+8,sub))return false;
    }
    return p(base+0x6c8cec8,again)&&again==engine
        &&p(engine+0x60,again)&&again==environment&&p(environment+0xf68,again)&&again==manager;
}
}
