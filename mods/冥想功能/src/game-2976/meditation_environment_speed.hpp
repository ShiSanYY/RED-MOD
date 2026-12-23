#pragma once
#include <cmath>
#include <cstdint>
namespace meditation::environment_speed {
using Address=std::uintptr_t;
inline constexpr float factor=8.f;
inline constexpr Address points[]={0x3b4be01,0x3dcf432,0x3c619ad};
inline constexpr const char* prefixes[]={
    "c5fa58dbc5fa119948020000c5fa108154020000c5fa118158020000c5fa58c2",
    "c5f25897c0030000c5fa108f48020000c5fa1197c0030000c5fa119fbc030000",
    "c5fa110d13f31603488b442450488b4830488b01488b90d8000000ffd2488bf0"};
inline float delta(float original,bool enabled){
    return enabled&&std::isfinite(original)&&original>0&&original<=.25f?original*factor:original;
}
template<class Memory> bool receiver(Memory& m,Address base,Address self,bool require_self){
    Address engine{},env{},vt{},again{};
    if(!m.read(base+0x6c8cec8,&engine,8)||!m.read(engine,&vt,8)||vt!=base+0x5d51840
        ||!m.read(engine+0x60,&env,8)||!m.read(env,&vt,8)||vt!=base+0x5d20718
        ||(require_self&&self!=env))return false;
    return m.read(base+0x6c8cec8,&again,8)&&again==engine&&m.read(engine+0x60,&again,8)&&again==env;
}
// Each location is immediately around one native addition. No frame delta,
// character update parameter, wind strength, weather choice, or global QPC changes.
template<class Context> float adjust(Context& ctx,unsigned kind,bool enabled){
    if(kind>2)return 0;
    const float original=kind==0?ctx.xmm0.f32[0]:kind==1?ctx.xmm1.f32[0]:ctx.xmm2.f32[0];
    const float next=delta(original,enabled);
    if(next==original||!std::isfinite(original))return 0;
    if(kind==0)ctx.xmm0.f32[0]=next;
    else if(kind==1)ctx.xmm1.f32[0]=next;
    else {
        // This site is after the native fixed-step addition and before its store.
        // Keep the step register unchanged for later native calculations.
        const float value=ctx.xmm1.f32[0];
        if(!std::isfinite(value)||std::abs(value)>1.e8f)return 0;
        ctx.xmm1.f32[0]=value+(next-original);
    }
    return next-original;
}
}
