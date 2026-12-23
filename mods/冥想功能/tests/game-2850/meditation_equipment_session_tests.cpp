#include "meditation_equipment_session.hpp"
#include <iostream>
#include <stdexcept>
namespace eq=meditation::equipment;
void check(bool b){if(!b)throw std::runtime_error("equipment session failed");}
struct Api {
    std::array<bool,7> live{true,true,true,true,true,true,true};
    std::array<eq::Transform,7> pose{};
    std::array<unsigned,7> masks{},render{},writes{};
    std::array<bool,7> frozen{};
    std::array<bool,7> component_enabled{true,true,true,true,true,true,true};
    int failed_enable{-1};
    std::array<float,7> opacity_values{1,1,1,1,1,1,1};
    std::array<unsigned,7> opacity_writes{};
    int failed_opacity{-1};
    bool opacity(const eq::Model& m,float value){
        check(live[m.key]);opacity_values[m.key]=value;++opacity_writes[m.key];
        return int(m.key)!=failed_opacity||value!=0.f;
    }
    bool enabled(const eq::Model& m,bool value){check(live[m.key]);component_enabled[m.key]=value;++writes[m.key];return int(m.key)!=failed_enable||value;}
    unsigned local_count{},world_count{},freeze_count{};
    bool owns(const eq::Snapshot&,const eq::Model& m,bool allow_frozen){return live[m.key]&&(!frozen[m.key]||allow_frozen);}
    bool freeze(const eq::Model& m,bool enabled){check(live[m.key]);frozen[m.key]=enabled;++freeze_count;++writes[m.key];return true;}
    bool fixed(const eq::Model& m,const eq::Transform& local,const eq::Transform& world){
        auto observed=pose[m.key];observed.position[0]+=.125f;
        return frozen[m.key]&&std::memcmp(&pose[m.key],&local,44)==0&&eq::same_world_pose(observed,world);}
    int failed_world{-1};
    bool world(const eq::Model& m,const eq::Transform& t,eq::Transform& stored){check(live[m.key]);pose[m.key]=t;pose[m.key].position[0]-=.125f;
        stored=pose[m.key];++writes[m.key];++world_count;return int(m.key)!=failed_world;}
    bool local(const eq::Model& m,const eq::Transform& t){check(live[m.key]);pose[m.key]=t;++writes[m.key];++local_count;return true;}
    bool hidden(const eq::Snapshot&,const eq::Model& m,bool hidden,bool independent){check(live[m.key]);
        masks[m.key]=(masks[m.key]&~2u)|(hidden?2u:0u);render[m.key]=(render[m.key]&~1u)|unsigned(independent);++writes[m.key];return true;}
    void bone_tick(){for(unsigned i=0;i<7;++i)if(!frozen[i])pose[i].position[0]+=.5f;}
};
int main(){
    eq::Snapshot snapshot{};
    for(unsigned i=0;i<7;++i){auto& m=snapshot.models[i];m.record=i+1;m.entity=100+i;m.key=i;m.mask=i&1?2:0;
        m.original.position={float(i),float(i+1),float(i+2)};m.bounds={-.1f,-.05f,-1.f,.1f,.05f,.2f};m.inherit={1,1,1};m.render_flags=i%2;}
    for(unsigned cycle=0;cycle<1000;++cycle){
        Api api;eq::Session session;for(unsigned i=0;i<7;++i){api.masks[i]=snapshot.models[i].mask|0x80;api.render[i]=snapshot.models[i].render_flags|0x40;}
        check(session.begin(api,snapshot,{15,200,-499},1.1f));check(!session.begin(api,snapshot,{0,0,0},0));
        check(api.world_count==4&&api.local_count==0);
        for(unsigned i=0;i<7;++i)check(api.masks[i]==(eq::ground_role(i)?0x80u:0x82u));
        for(unsigned frame=0;frame<240;++frame){api.bone_tick();check(session.hold(api));}
        for(unsigned i=0;i<7;++i)check(api.render[i]==0x41);
        for(unsigned i=0;i<7;++i)check(api.component_enabled[i]==eq::ground_role(i));
#ifdef SEQUENCE_EQUIPMENT_V9
        for(unsigned i=0;i<7;++i){check(api.opacity_values[i]==(eq::ground_role(i)?1.f:0.f));
            if(eq::ground_role(i))check(api.opacity_writes[i]==0);}
        api.opacity_values[4]=.75f;check(session.hold(api)&&api.opacity_values[4]==0.f);
#endif
        api.component_enabled[1]=true;check(session.hold(api)&&!api.component_enabled[1]);
        api.masks[0]|=0x100;api.render[0]|=0x80;check(session.hold(api));check(session.restore(api));check(!session.active());
        check(api.world_count==4&&api.local_count==4&&api.freeze_count==8);
        for(unsigned i=0;i<7;++i){check((api.masks[i]&2)==snapshot.models[i].mask);
            check(!api.frozen[i]);check((api.render[i]&1)==(snapshot.models[i].render_flags&1));
            check(api.component_enabled[i]==bool(snapshot.models[i].enabled));
#ifdef SEQUENCE_EQUIPMENT_V9
            check(api.opacity_values[i]==snapshot.models[i].opacity);
#endif
            if(eq::ground_role(i))check(std::memcmp(&api.pose[i],&snapshot.models[i].original,44)==0);}
        check(api.masks[0]&0x100);check(api.render[0]&0x80);auto writes=api.writes;check(session.restore(api));check(api.writes==writes);
    }
    Api api;eq::Session session;api.live[2]=false;check(!session.begin(api,snapshot,{0,0,0},0));
    for(auto writes:api.writes)check(writes==0);
    api.live[2]=true;check(session.begin(api,snapshot,{0,0,0},0));auto before=api.writes;
    api.live[2]=false;check(!session.hold(api));check(!session.active());check(api.writes[2]==before[2]);
    check(api.local_count==3);check(api.writes[0]>before[0]);
    eq::Session invalid;check(!invalid.begin(api,snapshot,{NAN,0,0},0));
    Api failing;failing.failed_world=2;eq::Session partial;
    check(!partial.begin(failing,snapshot,{0,0,0},0));check(!partial.active());
    check(partial.failure==eq::Session::Failure::world&&partial.failure_model==2&&partial.rollback_complete);
    check(failing.local_count==2&&failing.writes[5]==0);
    check(std::memcmp(&failing.pose[0],&snapshot.models[0].original,44)==0);
    check(std::memcmp(&failing.pose[2],&snapshot.models[2].original,44)==0);
    check(!failing.frozen[0]&&!failing.frozen[2]);
    Api overridden;eq::Session conflict;check(conflict.begin(overridden,snapshot,{0,0,0},0));
    overridden.frozen[0]=false;overridden.bone_tick();check(!conflict.hold(overridden));
    check(overridden.world_count==4&&overridden.local_count==4); // Restore; never fight another owner each frame.
    Api enable_failure;enable_failure.failed_enable=3;eq::Session render_partial;
    check(!render_partial.begin(enable_failure,snapshot,{0,0,0},0));
    check(render_partial.failure==eq::Session::Failure::renderer&&render_partial.failure_model==3&&render_partial.rollback_complete);
    for(bool enabled:enable_failure.component_enabled)check(enabled);
    snapshot.models[1].enabled=0;Api prehidden;prehidden.component_enabled[1]=false;eq::Session preserve;
    check(preserve.begin(prehidden,snapshot,{0,0,0},0)&&preserve.restore(prehidden));check(!prehidden.component_enabled[1]);
#ifdef SEQUENCE_EQUIPMENT_V9
    snapshot.models[1].opacity=.35f;snapshot.models[3].opacity=0.f;
    Api partial_alpha;partial_alpha.opacity_values[1]=.35f;partial_alpha.opacity_values[3]=0.f;eq::Session alpha_preserve;
    check(alpha_preserve.begin(partial_alpha,snapshot,{0,0,0},0)&&alpha_preserve.restore(partial_alpha));
    check(partial_alpha.opacity_values[1]==.35f&&partial_alpha.opacity_values[3]==0.f);
    Api alpha_failure;alpha_failure.failed_opacity=4;eq::Session alpha_partial;
    check(!alpha_partial.begin(alpha_failure,snapshot,{0,0,0},0));
    check(alpha_partial.failure==eq::Session::Failure::opacity&&alpha_partial.failure_model==4&&alpha_partial.rollback_complete);
    check(alpha_failure.opacity_values[1]==.35f&&alpha_failure.opacity_values[3]==0.f&&alpha_failure.opacity_values[4]==1.f);
    check(alpha_failure.opacity_writes[0]==0&&alpha_failure.opacity_writes[2]==0&&alpha_failure.opacity_writes[5]==0&&alpha_failure.opacity_writes[6]==0);
    std::cout<<"PASS V9 native alpha scope, original fractional/zero alpha restoration, hold re-hide, partial failure rollback; ground swords and lamp never faded\n";
#endif
    std::cout<<"PASS 1000 cycles / 240 animated bone frames each, one-time placement, inheritance restoration, independent visibility and original render-bit restoration, partial failure and replaced-object cleanup\n";
}
