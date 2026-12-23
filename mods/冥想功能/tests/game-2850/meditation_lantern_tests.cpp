#include "meditation_lantern.hpp"
#include <iostream>
#include <stdexcept>
namespace lamp=meditation::lantern;
namespace eq=meditation::equipment;
void check(bool b){if(!b)throw std::runtime_error("lantern lifecycle failed");}
struct Api {
    lamp::Existing state=lamp::Existing::off;bool live=true;unsigned fail_at{};
    unsigned creates{},stops{},releases{};lamp::WorldPose last{};
    lamp::Existing existing(const eq::Snapshot&){return state;}
    bool create(const eq::Snapshot&,std::string_view name,const lamp::WorldPose& p,lamp::Handle& h){
        check(name==lamp::presets[creates]);h.weak=10+creates;h.scene=20+creates;last=p;++creates;return creates!=fail_at;}
    bool alive(const lamp::Handle& h){check(h.weak==10||h.weak==11);return live;}
    bool dispose(lamp::Handle& h){check(h.weak==10||h.weak==11);if(live)++stops;++releases;h={};return true;}
};
int main(){
    eq::Snapshot s;s.models[5].record=1;eq::Transform pose;pose.position={-300,100,200};pose.tile={-7,5};
    for(unsigned cycle=0;cycle<1000;++cycle){Api a;lamp::Session session;
        check(session.begin(a,s,pose));check(!session.borrowed());check(!session.begin(a,s,pose));
        check(a.last.position[0]==-7300&&a.last.position[2]==5200);
        for(unsigned frame=0;frame<500;++frame)check(session.hold(a));
        check(a.creates==2&&a.stops==0);check(session.finish(a));check(session.finish(a));
        check(a.stops==2&&a.releases==2&&!session.active());
    }
    Api lit;lit.state=lamp::Existing::on;lamp::Session borrowed;
    check(borrowed.begin(lit,s,pose)&&borrowed.borrowed());check(borrowed.finish(lit));
    check(lit.creates==0&&lit.stops==0&&lit.releases==0);
    Api partial;partial.fail_at=1;lamp::Session failed;check(!failed.begin(partial,s,pose));
    check(partial.stops==1&&partial.releases==1);
    Api second;second.fail_at=2;lamp::Session second_failed;check(!second_failed.begin(second,s,pose));
    check(second.stops==2&&second.releases==2&&!second_failed.active());
    Api replaced;lamp::Session destroyed;check(destroyed.begin(replaced,s,pose));replaced.live=false;
    check(!destroyed.hold(replaced));check(replaced.stops==0&&replaced.releases==2);
    Api unknown;unknown.state=lamp::Existing::unknown;lamp::Session refused;
    check(!refused.begin(unknown,s,pose)&&unknown.creates==0);
    pose.position[0]=NAN;check(!refused.begin(unknown,s,pose));
    check(lamp::known(lamp::presets[0])&&lamp::known(lamp::presets[1]));
    check(!lamp::known("foreign_fire")&&!lamp::known("cdfx_com_lamp_001a_preset_010"));
    s.models[5].bounds={-.076f,-.076f,-.349f,.076f,.076f,.014f};
    pose={};pose.rotation={-.70710678f,0,0,.70710678f};pose.position={1,2,3};
    lamp::WorldPose emission;check(lamp::emission_pose(s,pose,emission));
    check(std::abs(emission.position[1]-1.8325f)<.0001f&&std::abs(emission.rotation[3]-1.f)<.0001f);
    check(!lamp::known("fx_lamp_a__fire1.action.effect.extra"));
    check(lamp::emitting(0x8a)&&!lamp::emitting(0x188)&&!lamp::emitting(0x18a)&&!lamp::emitting(0x8e));
    check(!lamp::known(lamp::handheld_spot));
    std::cout<<"PASS 1000 lamp cycles, light and flame created once each, world tiles, upright mesh-centre emission, borrow original light without stopping it, rollback on first/second creation failure, destroyed effect refusal and invalid input rejection\n";
}
