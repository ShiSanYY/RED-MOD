#pragma once
namespace meditation {
struct PlaybackInput {
    bool may_play{},direction{};
};
inline PlaybackInput playback_input(bool allow_background,bool focused,bool direction_down){
    return {allow_background||focused,focused&&direction_down};
}
}
