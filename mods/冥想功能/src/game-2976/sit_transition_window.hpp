#pragma once
#include "native_clip_clock.hpp"
namespace meditation::native {
// Queue the native loop in the final animation frame, before the engine can
// evaluate a standing fallback. Never skip the body of the sitting animation.
inline bool final_sit_frame(const ClipClockSample& sample,const ClipClockExpectation& expected,float delta){
    if(!matches_clock(sample,expected)||sample.wrap||sample.boundary_flag
        ||!std::isfinite(delta)||delta<=0||delta>0.1f
        ||!std::isfinite(sample.current)||!std::isfinite(sample.previous)
        ||sample.current<sample.previous||sample.previous<0||sample.end<=0)return false;
    const float remaining=sample.end-sample.current;
    return sample.current>=sample.end*.95f&&remaining>=0&&remaining<=delta;
}
}
