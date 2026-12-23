#include "sequence_ready_claim.hpp"
#include "background_playback.hpp"
#include <iostream>
#include <stdexcept>
using namespace meditation::sequence_trial;
void require(bool condition,const char* reason){if(!condition)throw std::runtime_error(reason);}
int main(){try{
    Gate gate;require(gate.arm(1,100),"arm failed");
    require(!take_ready(gate,101,false,false)&&gate.state()==Gate::pending,"focus consumed command");
    require(!take_ready(gate,102,true,true)&&gate.state()==Gate::pending,"direction consumed command");
    require(take_ready(gate,103,true,false)==1&&gate.state()==Gate::claimed,"ready command not claimed");
    require(!take_ready(gate,104,true,false)&&!gate.arm(2,104),"lifetime limit reset");
    Gate timed;timed.arm(1,100);require(!take_ready(timed,10100,false,false)&&timed.state()==Gate::expired,"focus wait bypassed expiration");
    Gate cancelled;cancelled.arm(1,100);cancelled.cancel();require(!take_ready(cancelled,101,true,false),"cancelled command executed");
    Gate background;background.arm(1,100);
    const auto input=meditation::playback_input(true,false,true);
    require(take_ready(background,101,input.may_play,input.direction)==1,"background typing blocked authorized playback");
    Gate foreground;foreground.arm(1,100);const auto held=meditation::playback_input(true,true,true);
    require(!take_ready(foreground,101,held.may_play,held.direction),"foreground movement ignored");
    std::cout<<"PASS: initial focus/direction defer claim; native-ready claim remains unique; expiration and cancellation preserved.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
