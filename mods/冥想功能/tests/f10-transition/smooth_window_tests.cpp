#ifdef NDEBUG
#undef NDEBUG
#endif
#include "sit_transition_window.hpp"
#include <cassert>
int main(){
    using namespace meditation::native;
    ClipClockSample s{};s.player=0x10000;s.name_space=0x20000;s.resource=0x30000;s.id=7;s.key=0x377b9c4d;s.channel=0;s.end=3.5f;s.current=3.49f;s.previous=3.47f;
    ClipClockExpectation e{s.player,s.name_space,s.resource,s.id,s.key,s.channel,s.end};
    assert(final_sit_frame(s,e,.02f));
    s.current=3.4f;assert(!final_sit_frame(s,e,.02f));s.current=3.49f;
    assert(!final_sit_frame(s,e,0));assert(!final_sit_frame(s,e,.2f));
    s.id++;assert(!final_sit_frame(s,e,.02f));s.id--;
    s.channel=1;assert(!final_sit_frame(s,e,.02f));s.channel=0;
    s.wrap=1;assert(!final_sit_frame(s,e,.02f));s.wrap=0;
    s.current=3.51f;assert(!final_sit_frame(s,e,.02f));
}
