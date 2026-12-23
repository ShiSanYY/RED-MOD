#include "draw_fade.hpp"
#include <iostream>
#undef NDEBUG
#include <cassert>
using namespace mounted;
struct Api {
    float value=.8f;bool live=true,fail=false,read_fail=false;unsigned writes=0;
    bool alive(const Model&){return live;}
    bool enabled(const Model&){return live;}
    bool opacity_value(const Model&,float& out){out=value;return live&&!read_fail;}
    bool opacity(const Model&,float target){if(fail)return false;value=target;++writes;return true;}
};
int main(){
    Model m{};m.actor=1;m.component=2;m.reference=3;m.entity=4;m.scene_id=5;m.visible=true;
    DrawClock c{1,2,3,0,1.333333f};
    for(unsigned fps:{30,60,144}){
        Api a;DrawFade fade;m.pose=Pose::back;assert(fade.apply(a,m,nullptr));m.pose=Pose::hand;
        float previous=0;
        for(unsigned i=0;i<fps*2;++i){
            c.current=float(i)/fps;
            m.visible=a.value>0.f;
            assert(fade.apply(a,m,&c));assert(a.value>=previous&&a.value<=.8f);
            if(i==0)assert(a.value==0);if(c.current>=c.duration/2)assert(a.value==.8f);
            previous=a.value;
        }
        assert(fade.restore(a)&&a.value==.8f);m.visible=true;
    }
    c.current=0;
    for(unsigned mode=0;mode<8;++mode){
        Api a;DrawFade f;m.pose=Pose::back;assert(f.apply(a,m,nullptr));m.pose=Pose::hand;
        assert(f.apply(a,m,nullptr));assert(f.apply(a,m,&c)&&a.value==0);
        if(mode==0){a.value=.3f;assert(f.restore(a)&&a.value==.3f);}
        else if(mode==1){a.live=false;auto n=a.writes;assert(f.restore(a)&&a.writes==n);}
        else {assert(f.restore(a)&&a.value==.8f);
            if(mode==2)f.cancel();
            if(mode==3){m.pose=Pose::back;assert(f.apply(a,m,nullptr));}
            if(mode==4){m.scene_id++;assert(f.apply(a,m,&c));m.scene_id--;}
            if(mode==5){auto replaced=c;replaced.request++;assert(f.apply(a,m,&replaced));}
            if(mode==6)assert(f.apply(a,m,nullptr));
            if(mode==7){m.visible=false;assert(f.apply(a,m,&c));m.visible=true;}
            assert(a.value==.8f);
        }
    }
    // Loading a save with an already-drawn sword never starts a fade.
    Api a;DrawFade f;m.pose=Pose::hand;assert(f.apply(a,m,&c)&&a.writes==0);
    // Pause preserves progress; time reversal aborts, rather than hiding again.
    m.pose=Pose::back;assert(f.apply(a,m,nullptr));m.pose=Pose::hand;c.current=.2f;
    assert(f.apply(a,m,&c));float paused=a.value;assert(f.restore(a));assert(f.apply(a,m,&c)&&a.value==paused);
    assert(f.restore(a));c.current=.1f;assert(f.apply(a,m,&c)&&a.value==.8f);
    {Api api;DrawFade fade;m.pose=Pose::back;c.current=0;assert(fade.apply(api,m,nullptr));m.pose=Pose::hand;
     assert(fade.apply(api,m,&c)&&api.value==0);api.fail=true;assert(!fade.restore(api));
     api.fail=false;assert(fade.restore(api)&&api.value==.8f);}
    // No fully opaque frame while the socket event precedes its draw clock.
    {Api api;DrawFade fade;m.pose=Pose::back;assert(fade.apply(api,m,nullptr));m.pose=Pose::hand;
     assert(fade.apply(api,m,nullptr)&&api.value==0);m.visible=false;c.current=.1f;
     assert(fade.apply(api,m,&c)&&api.value>0&&api.value<.8f);assert(fade.restore(api));m.visible=true;}
    {Api api;DrawFade fade;m.pose=Pose::back;assert(fade.apply(api,m,nullptr));m.pose=Pose::hand;
     for(unsigned i=0;i<20;++i){m.visible=api.value>0;assert(fade.apply(api,m,nullptr));}
     assert(api.value==.8f);m.visible=true;}
    {Api api;DrawFade fade;m.pose=Pose::back;assert(fade.apply(api,m,nullptr));m.pose=Pose::hand;c.current=.2f;
     assert(fade.apply(api,m,&c));api.read_fail=true;assert(!fade.restore(api));api.read_fail=false;
     assert(fade.restore(api)&&api.value==.8f);}
    {Api api;DrawFade fade;m.pose=Pose::back;assert(fade.apply(api,m,nullptr));m.pose=Pose::hand;c.current=.2f;
     assert(fade.apply(api,m,&c));api.value=.37f;c.current=.3f;
     assert(fade.apply(api,m,&c)&&api.value==.37f&&fade.foreign_writes==1);}
    {Api api;DrawFade fade;m.pose=Pose::back;assert(fade.apply(api,m,nullptr));m.pose=Pose::hand;c.current=.2f;
     assert(fade.apply(api,m,&c));auto other=c;other.request++;assert(fade.apply(api,m,&other)&&api.value==.8f);}
    std::cout<<"PASS draw fade: 30/60/144 FPS, 0-to-native opacity by half-time, pause, reverse, interruption, stow, foreign write, dead/replaced model, replaced clock, native-hidden sword, initial hand\n";
}
