#include "session_fixture.hpp"
int main(){
    eq::Snapshot s{};
    for(unsigned i=0;i<4;++i){auto& m=s.models[i];m.record=i+1;m.entity=100+i;m.key=i;
        m.bounds={-.1f,-.05f,-1.f,.1f,.05f,.2f};m.inherit={1,1,1};m.mask=i%2?2:0;
        m.opacity=i%2?.3f:1.f;m.enabled=i==1?0:1;m.render_flags=i%2;}
    for(unsigned cycle=0;cycle<1000;++cycle){
        Api api;eq::Session session;
        for(unsigned i=0;i<4;++i){api.opacity_values[i]=s.models[i].opacity;api.component_enabled[i]=s.models[i].enabled;}
        check(session.begin(api,s,{0,100,0},.5f,true));check(api.world_count==4);
        for(unsigned frame=0;frame<240;++frame){api.bone_tick();check(session.hold(api));}
        check(api.world_count==4);check(api.writes[4]==0);check(api.opacity_writes[4]==0);
        for(unsigned i=0;i<4;++i)check(api.opacity_values[i]==1.f&&api.component_enabled[i]&&(api.masks[i]&2)==0);
        check(session.restore(api));check(api.local_count==4);
        for(unsigned i=0;i<4;++i){check(!api.frozen[i]);check(api.opacity_values[i]==s.models[i].opacity);
            check(api.component_enabled[i]==bool(s.models[i].enabled));check((api.masks[i]&2)==s.models[i].mask);
            check(std::memcmp(&api.pose[i],&s.models[i].original,44)==0);}
    }
    for(int i=0;i<4;++i){Api api;api.failed_world=i;eq::Session session;
        check(!session.begin(api,s,{0,0,0},0,true));check(session.rollback_complete);
        for(unsigned j=0;j<4;++j)check(!api.frozen[j]);check(api.writes[4]==0);}
    Api changed;eq::Session active;check(active.begin(changed,s,{0,0,0},0,true));
    changed.live[1]=false;const auto writes=changed.writes[1];check(!active.hold(changed));check(changed.writes[1]==writes);
    Api invalid;eq::Session refused;s.models[4].record=5;
    check(!refused.begin(invalid,s,{0,0,0},0,true));for(auto w:invalid.writes)check(w==0);
    std::cout<<"PASS F10 1000 cycles x 240 frames, four one-time placements, untouched shield, original fade/enable restoration, partial rollback, replaced object\n";
}
