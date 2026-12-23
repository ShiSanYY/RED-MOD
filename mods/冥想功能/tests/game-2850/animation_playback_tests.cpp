#include "animation_playback.hpp"
#include <cstdio>
#include <cstdlib>
#include <type_traits>
using namespace meditation;
void check(bool value) { if (!value) std::abort(); }
int main() {
    static_assert(!std::is_copy_constructible_v<AnimationPlayback>);
    static_assert(!std::is_move_constructible_v<AnimationPlayback>);
    PlaybackKey key{7, 3, 91};
    {
        AnimationPlayback a(key);
        check(!a.take_completion());
        check(!a.event(key, PlaybackEvent::NaturalEnd));
        check(a.event(key, PlaybackEvent::Started));
        check(a.event(key, PlaybackEvent::NaturalEnd));
        check(!a.take_completion());
        check(a.event(key, PlaybackEvent::Released));
        auto done = a.take_completion(); check(done && done->operation == 7 && done->success);
        check(!a.take_completion()); check(!a.event(key, PlaybackEvent::Released));
    }
    {
        AnimationPlayback a(key);
        check(!a.event({6,3,91}, PlaybackEvent::Started));
        check(!a.event({7,2,91}, PlaybackEvent::Started));
        check(!a.event({7,3,90}, PlaybackEvent::Started));
        check(a.state() == PlaybackState::AwaitingStart);
    }
    {
        AnimationPlayback a(key); a.cancel();
        check(!a.take_completion());
        check(!a.event(key, PlaybackEvent::Started));
        check(a.take_stop_request(3).has_value());
        check(!a.take_stop_request(3));
        a.event(key, PlaybackEvent::Released);
        check(!a.take_completion()->success);
    }
    {
        AnimationPlayback a(key); a.event(key, PlaybackEvent::Started);
        a.event(key, PlaybackEvent::NaturalEnd); a.cancel();
        a.event(key, PlaybackEvent::Released); check(!a.take_completion()->success);
    }
    {
        AnimationPlayback a(key); a.event(key, PlaybackEvent::Started);
        a.event(key, PlaybackEvent::Interrupted);
        check(!a.event(key, PlaybackEvent::NaturalEnd));
        check(!a.take_completion()); a.event(key, PlaybackEvent::Released);
        check(!a.take_completion()->success);
    }
    {
        AnimationPlayback a(key); a.event(key, PlaybackEvent::Released);
        check(!a.take_completion()->success);
    }
    {
        AnimationPlayback a(key); a.event(key, PlaybackEvent::Started);
        a.cancel(); a.world_changed(4);
        check(!a.take_stop_request(3)); check(!a.take_stop_request(4));
        check(!a.event(key, PlaybackEvent::Released)); check(!a.take_completion()->success);
    }
    {
        AnimationPlayback a({0,3,91}); check(!a.valid());
        check(!a.event({0,3,91}, PlaybackEvent::Released)); check(!a.take_completion());
    }
    {
        // Actual integration boundary: only verified completion advances dance.
        Controller controller({true,true,true,true,true,true,true,true,true,true,true,true,0x1f});
        Frame f; f.player_valid=f.alive=f.grounded=f.focused=f.gameplay=true;
        f.combat=Combat::Peaceful; f.world_generation=3; f.enter_down=true;
        auto desired=controller.tick(f);
        AnimationPlayback a({desired.operation,3,91});
        PlaybackKey own{desired.operation,3,91};
        a.event(own,PlaybackEvent::Started); a.event(own,PlaybackEvent::NaturalEnd);
        check(controller.desired().phase==Phase::SwordDance);
        a.event(own,PlaybackEvent::Released);
        controller.complete(*a.take_completion(),0);
        check(controller.desired().phase==Phase::ReleaseDanceCamera);
        controller.complete({controller.desired().operation,true},0); // Separate camera release acknowledgement.
        check(controller.desired().phase==Phase::SitDown);
    }
    {
        auto old=allocate_playback_key(7,3), fresh=allocate_playback_key(7,3);
        check(old && fresh && old->instance != fresh->instance);
        AnimationPlayback a(*fresh);
        check(!a.event(*old,PlaybackEvent::Started));
        check(!a.event(*old,PlaybackEvent::Released));
        check(!a.take_completion());
        a.event(*fresh,PlaybackEvent::Started);
        a.event(*fresh,PlaybackEvent::NaturalEnd);
        a.event(*fresh,PlaybackEvent::Released);
        check(a.take_completion()->success);
    }
    {
        check(!allocate_playback_key(0,3));
        auto before=allocate_playback_key(8,3), after=allocate_playback_key(8,4);
        check(before && after && after->instance > before->instance);
    }
    std::puts("11/11 passed (offline feedback gate; no native animation playback)");
}
