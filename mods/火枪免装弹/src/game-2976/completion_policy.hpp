#pragma once
#include <cmath>
namespace firearm {
// One native update reaches the end. This is not a persistent speed setting.
inline float completion_delta(unsigned mode,float current,float delta,float rate,float end) {
    if(mode!=2||!std::isfinite(current)||!std::isfinite(delta)||!std::isfinite(rate)||!std::isfinite(end)
       ||current<0||end<0.1f||end>15||current>=end||delta<=0||delta>0.25f||rate<0.1f||rate>32)return delta;
    const float step=(end-current+0.0001f)/rate;
    return step>delta?step:delta;
}
}
