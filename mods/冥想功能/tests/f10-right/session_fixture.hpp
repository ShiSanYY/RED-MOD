#include "meditation_equipment_session.hpp"
#include <iostream>
#include <stdexcept>
namespace eq=meditation::equipment;
void check(bool b){if(!b)throw std::runtime_error("equipment session failed");}
struct Api {
    std::array<bool,5> live{true,true,true,true,true};
    std::array<eq::Transform,5> pose{};
    std::array<unsigned,5> masks{},render{},writes{};
    std::array<bool,5> frozen{};
    std::array<bool,5> component_enabled{true,true,true,true,true};
    int failed_enable{-1};
    std::array<float,5> opacity_values{1,1,1,1,1};
    std::array<unsigned,5> opacity_writes{};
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
    void bone_tick(){for(unsigned i=0;i<5;++i)if(!frozen[i])pose[i].position[0]+=.5f;}
};

