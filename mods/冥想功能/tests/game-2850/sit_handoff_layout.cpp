// Own-artifact forensic layout only; never loaded into the game.
#include "sequence_sit_handoff.hpp"
#include <cstddef>
#include <cstdio>
using H=meditation::sequence_sit::Handoff;
int main(){
    static_assert(sizeof(H)==64);
    static_assert(offsetof(H,state_)==0&&offsetof(H,identity_)==8&&offsetof(H,deadline_)==48);
    static_assert(offsetof(H,attempts_)==56&&offsetof(H,channels_)==60);
    std::puts("Verified own Handoff layout: size64 state0 identity8 deadline48 attempts56 channels60");
}
