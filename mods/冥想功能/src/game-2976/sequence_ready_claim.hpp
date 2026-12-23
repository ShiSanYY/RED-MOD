#pragma once
#include "sequence_trial_gate.hpp"
namespace meditation::sequence_trial {
// An unfocused window or held direction does not claim the single command.
// The original ten-second expiration and lifetime limit remain intact.
inline std::uint64_t take_ready(Gate& gate,std::uint64_t now,bool focused,bool direction_down){
    gate.expire(now);
    return focused&&!direction_down?gate.take(now):0;
}
}
