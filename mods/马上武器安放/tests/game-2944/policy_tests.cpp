#include "mount_policy.hpp"
#include <iostream>
#include <map>
#include <limits>
#undef NDEBUG
#include <cassert>
using namespace mounted;
struct Mock {
    struct Object {Transform local;std::array<std::uint8_t,3> inherit{1,1,1};bool alive=true;bool hand=false;};
    std::map<Address,Object> objects;Address fail_world{};unsigned mutations{};
    bool alive(const Model& m){return objects.at(m.entity).alive;}
    bool hand_off(const Model& m){auto& o=objects.at(m.entity);
        if(!o.hand||!same_pose(o.local,Transform{})||o.inherit!=std::array<std::uint8_t,3>{0,0,1})return false;
        o.inherit=m.inherit;++mutations;return true;}
    bool matches(const Model& m,const Transform& written){return same_pose(objects.at(m.entity).local,written);}
    bool inherit(const Model& m,std::array<std::uint8_t,3> v){objects.at(m.entity).inherit=v;++mutations;return true;}
    bool local(const Model& m,const Transform& v){objects.at(m.entity).local=v;++mutations;return true;}
    bool world(const Model& m,const Transform& v,Transform& stored){objects.at(m.entity).local=v;stored=v;++mutations;return m.entity!=fail_world;}
};
Snapshot fixture(){Snapshot s{};s.player=100;s.horse=200;s.horse_id=0xb0100002;s.horse_pose.position={499,20,-499};
    for(unsigned i=0;i<2;++i){s.models[i].entity=1000+i;s.models[i].visible=true;s.models[i].pose=Pose::back;s.models[i].inherit={1,1,1};}
    return s;
}
int main(){
    // Reproduce socket switches between frame callbacks, including the draw's
    // all-parts reset followed by the hand event. Repair must finish per event.
    {Mock api;auto s=fixture();Session session;Settings cfg;
     for(auto& m:s.models)api.objects[m.entity]={};
     for(unsigned n=0;n<1000;++n){
        s.models[0].pose=Pose::back;assert(session.apply(api,s,cfg));
        assert(session.restore(api)); // Before all-parts reset.
        for(auto& [id,o]:api.objects){(void)id;assert(same_pose(o.local,Transform{}));assert((o.inherit==std::array<std::uint8_t,3>{1,1,1}));}
        assert(session.apply(api,s,cfg)); // All-parts reset still leaves scabbard/sword on horse.
        assert(session.restore(api)); // Before explicit draw.
        s.models[0].pose=Pose::hand;api.objects[1000].hand=true;
        assert(session.apply(api,s,cfg));assert(!session.leases[0].active&&session.leases[1].active);
        assert(same_pose(api.objects[1000].local,Transform{}));
        assert(session.restore(api)); // Before explicit stow.
        s.models[0].pose=Pose::back;api.objects[1000].hand=false;
        assert(session.apply(api,s,cfg));assert(session.leases[0].active&&session.leases[1].active);
        Transform target;assert(placement(s.horse_pose,cfg,target));assert(same_pose(api.objects[1000].local,target));
        assert(session.restore(api)); // Next ordinary frame remains independently valid.
     }}
    assert(pose("Spine2_B_SubWeapon_Socket","Spine2_B_SubWeapon_ChildSocket")==Pose::back);
    assert(pose("RHand_Socket","Basic_ChildSocket")==Pose::hand);
    assert(pose("Pelvis_L_Socket","Basic_ChildSocket")==Pose::unknown);
    Settings cfg;Transform horse,target;
    for(unsigned i=0;i<1000;++i){float a=i*.013f;horse.rotation={0,std::sin(a/2),0,std::cos(a/2)};
        horse.position={499.9f,17,-499.9f};horse.tile={-11,2};assert(placement(horse,cfg,target));
        // Independent yaw formula plus integer world cells.
        double x=499.9f-11000.+std::cos(a)*cfg.left-std::sin(a)*cfg.forward;
        double z=-499.9f+2000.-std::sin(a)*cfg.left-std::cos(a)*cfg.forward;
        assert(std::abs(target.position[0]+1000.*target.tile[0]-x)<.002);
        assert(std::abs(target.position[2]+1000.*target.tile[1]-z)<.002);
        auto tip=rotate(target.rotation,{0,0,-1});
        // Independent expected axes: hilt leans forward 15 degrees, broad face inward.
        assert(std::abs(tip[1]+std::cos(3.141592653589793/12))<.00001);
        assert(std::abs(tip[0]-std::sin(a)*std::sin(3.141592653589793/12))<.00001);
        assert(std::abs(tip[2]-std::cos(a)*std::sin(3.141592653589793/12))<.00001);
        auto face=rotate(target.rotation,{0,1,0});
        assert(std::abs(face[0]+std::cos(a))<.00001);
        assert(std::abs(face[1])<.00001);
        assert(std::abs(face[2]-std::sin(a))<.00001);
        assert(std::abs(target.position[1]-18.65f)<.001f);
    }
    horse.rotation[0]=NAN;assert(!placement(horse,cfg,target));horse={};cfg.left=-.5f;assert(!placement(horse,cfg,target));cfg={};
    Mock api;auto s=fixture();for(auto& m:s.models)api.objects[m.entity]={};Session session;
    s.horse_needs_world=true;auto before=api.mutations;assert(!session.apply(api,s,cfg));assert(api.mutations==before);
    s.horse_needs_world=false;
    for(unsigned cycle=0;cycle<1000;++cycle){
        for(unsigned frame=0;frame<240;++frame){assert(session.restore(api));
            for(const auto& [_,o]:api.objects){assert(same_pose(o.local,Transform{}));assert((o.inherit==std::array<std::uint8_t,3>{1,1,1}));}
            s.models[0].pose=frame%60<30?Pose::back:Pose::hand;
            s.horse_pose.position[0]+=.025f;
            assert(session.apply(api,s,cfg));
            assert(session.leases[1].active);assert(session.leases[0].active==(s.models[0].pose==Pose::back));
        }
        assert(session.restore(api)); // dismount/teleport/character change releases both
    }
    s.models[0].pose=Pose::back;api.fail_world=1001;assert(!session.apply(api,s,cfg));
    for(auto& l:session.leases)assert(!l.active);
    for(const auto& [_,o]:api.objects)assert(same_pose(o.local,Transform{}));
    api.fail_world=0;assert(session.apply(api,s,cfg));api.objects[1000].alive=false;
    assert(session.restore(api));assert(!session.leases[0].active&&!session.leases[1].active);
    api.objects[1000]={};s.models[0].visible=false;assert(session.apply(api,s,cfg));assert(!session.leases[0].active);assert(session.restore(api));
    s.models[0].visible=true;assert(session.apply(api,s,cfg));api.objects[1000].local.position[0]+=10;
    auto writes=api.mutations;assert(!session.leases[0].restore(api));assert(api.mutations==writes); // unknown writer is not overwritten
    // Reproduce native draw reset between our post and next pre callback.
    Mock hand_api;auto hs=fixture();for(auto& m:hs.models)hand_api.objects[m.entity]={};Session hand_session;
    assert(hand_session.apply(hand_api,hs,cfg));auto& ho=hand_api.objects[1000];ho.local={};ho.inherit={0,0,1};ho.hand=true;
    assert(hand_session.restore(hand_api));assert((ho.inherit==std::array<unsigned char,3>{1,1,1}));
    hs.models[0].pose=Pose::hand;assert(hand_session.apply(hand_api,hs,cfg));
    assert(!hand_session.leases[0].active&&hand_session.leases[1].active);assert(hand_session.restore(hand_api));
    std::cout<<"PASS 240000 mounted/drawn frames, 1000 dismount cycles, yaw/tile geometry, partial failure rollback, replaced objects, hidden weapons, unknown writer refusal\n";
}
