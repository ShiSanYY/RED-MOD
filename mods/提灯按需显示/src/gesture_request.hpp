#pragma once
#include "vendor/native_clip_trial.hpp"
namespace lantern {
// Preserve channel, masks, locomotion parameters, looping and record ownership.
// Only the clip binding and its time interval are replaced.
inline void replace_gesture(meditation::native::Request98& request,
    const meditation::native::SelectedClip& target,
    const meditation::native::RequestApi& api) {
    api.assign_name(&request.clip.name_space,&target.name_space);
    api.assign_reference(&request.clip.resource,&target.resource);
    request.clip.name_key=target.name_key;
    request.start=request.current=request.previous=0;
    request.end=target.duration;
}
}
