#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "meditation_equipment.hpp"
#include <iostream>
#include <stdexcept>
using Address=std::uintptr_t;
Address image_base{};
#include "sequence_equipment_api.hpp"
#include "sequence_lantern_api.hpp"
void check(bool b){if(!b)throw std::runtime_error("lantern adapter failed");}
struct Graph {
    alignas(16) std::array<std::array<std::uint8_t,0x600>,34> blocks{};
    equipment::Snapshot s;
    Address at(unsigned i){return reinterpret_cast<Address>(blocks[i].data());}
    template<class T> void put(Address p,T value){std::memcpy(reinterpret_cast<void*>(p),&value,sizeof(value));}
    Graph(){
        image_base=reinterpret_cast<Address>(VirtualAlloc(nullptr,0x6c2e000,MEM_RESERVE,PAGE_NOACCESS));check(image_base!=0);
        for(Address offset:{0x5a81000u,0x6c2d000u})check(VirtualAlloc(reinterpret_cast<void*>(image_base+offset),4096,MEM_COMMIT,PAGE_READWRITE)!=nullptr);
        auto ptr=[&](Address p,Address v){put(p,v);};
        s.actor=at(0);s.control=at(2);s.state=at(5);s.map=at(6);s.root=at(14);
        auto& m=s.models[5];m.record=at(8);m.reference=at(9);m.component=at(10);m.entity_reference=at(11);m.entity=at(12);
        m.parent_reference=at(13);m.parent=at(14);m.parameters=at(15);m.render=at(16);m.render_state=at(17);m.key=7;m.scene_id=11;m.inherit={1,1,1};
        ptr(at(0)+0x68,at(1));ptr(at(1)+0x40,at(2));ptr(at(2)+8,at(0));ptr(at(2)+0x130,at(3));ptr(at(3),at(4));ptr(at(4)+8,at(5)+0x28);
        ptr(at(5),image_base+0x5a28090);ptr(at(5)+0xa0,at(6));ptr(at(5)+0x60,at(13));
        ptr(at(6)+0x58,at(7));put(at(6)+0x60,1u);put(at(7),7u);ptr(at(7)+8,at(8));
        ptr(at(8)+0x28,at(9));ptr(at(9)+8,at(10)+0x28);ptr(at(10),image_base+0x5a33e40);
        ptr(at(10)+0x60,at(11));ptr(at(11)+8,at(12)+0x28);ptr(at(12),image_base+0x546f4c0);
        put(at(12)+0x200,std::uint64_t(11));ptr(at(12)+0x80,at(13));ptr(at(13)+8,at(14)+0x28);ptr(at(14),image_base+0x546f4c0);
        ptr(at(10)+0xb8,at(15));ptr(at(10)+0x1c0,at(16));ptr(at(16)+0x1c0,at(17));
        ptr(image_base+0x6c2da18,at(18));ptr(at(18)+0x98,at(19));ptr(at(19)+0x30,at(20));ptr(at(20),image_base+0x5a81ab8);
        ptr(image_base+0x5a81ab8+0x80,image_base+0x2ef3980);ptr(image_base+0x5a81ab8+0xa0,image_base+0x2ef6b10);
        ptr(at(20)+0x48,at(22));ptr(at(20)+0x58,at(21));ptr(at(21)+0x5a0,at(22));
        ptr(at(23)+8,at(24)+0x28);put(at(24)+0x200,std::uint64_t(77));
    }
    void original_light(){
        put(at(12)+0x238,1u);put(at(12)+0x230,at(32));put(at(32),at(25));
        put(at(25)+0x80,at(26));put(at(26)+8,at(12)+0x28);
        put(at(25)+0x218,1u);put(at(25)+0x210,at(27));put(at(27),at(28));
        put(at(28),image_base+0x5a7e0b8);put(at(28)+0x60,at(29));put(at(29)+8,at(25)+0x28);
        put(at(28)+0xd0,at(30));put(at(30),at(31));
        std::memcpy(blocks[31].data(),lantern::presets[0].data(),lantern::presets[0].size()+1);
        put(at(28)+0x250,at(33));put(at(33),image_base+0x5a9ed68);
        put(at(33)+0x28,at(28));put(at(33)+0x88,0x8au);
    }
    ~Graph(){VirtualFree(reinterpret_cast<void*>(image_base),0,MEM_RELEASE);}
};
Graph* graph{};unsigned init_calls{},name_calls{},create_calls{},destroy_calls{},stop_calls{},release_calls{};
Address init_stub(Address p){++init_calls;graph->put(p,image_base+0x5a7e818);return p;}
void name_stub(Address p,const char* name){check(name==lantern::presets[0]);++name_calls;graph->put(p,reinterpret_cast<Address>(name));}
Address create_stub(Address manager,Address* out,const lantern::WorldPose* pose,Address params){
    check(manager==graph->at(19)&&name_calls==init_calls&&destroy_calls+1==init_calls);
    check(pose->position[0]==-7300&&pose->position[2]==5200);
    Address name{};std::memcpy(&name,reinterpret_cast<void*>(params+0x28),8);
    check(std::string_view(reinterpret_cast<const char*>(name))==lantern::presets[0]);
    *out=graph->at(23);++create_calls;return reinterpret_cast<Address>(out);
}
void destroy_stub(Address){++destroy_calls;}
void stop_stub(Address interface,Address scene,bool a,bool b,bool c,float fade){
    check(interface==graph->at(20)&&scene==graph->at(24)&&a&&b&&!c&&fade==0.f);++stop_calls;
}
Address release_stub(Address* p,const Address* empty){check(*p==graph->at(23)&&!*empty);*p=0;++release_calls;return reinterpret_cast<Address>(p);}
int main(){
    Graph g;graph=&g;LanternApi api;api.init=init_stub;api.assign_name=name_stub;api.create_native=create_stub;
    api.destroy_params=destroy_stub;api.end_native=stop_stub;api.release=release_stub;
    check(api.existing(g.s)==lantern::Existing::off);
    lantern::WorldPose pose{{1,1,1},{0,0,0,1},{-7300,100,5200}};lantern::Handle h;
    check(api.create(g.s,lantern::presets[0],pose,h));check(api.alive(h));
    check(h.scene==g.at(24)&&h.scene_id==77&&destroy_calls==1);check(api.dispose(h));
    check(stop_calls==1&&release_calls==1&&!h.weak);
    check(api.create(g.s,lantern::presets[0],pose,h));g.put(g.at(24)+0x200,std::uint64_t(78));
    check(!api.alive(h));check(api.dispose(h));check(stop_calls==1&&release_calls==2);
    check(api.create(g.s,lantern::presets[0],pose,h));g.put(g.at(19)+0x30,g.at(22));
    check(!api.dispose(h));check(stop_calls==1&&release_calls==3);g.put(g.at(19)+0x30,g.at(20));
    g.original_light();check(api.existing(g.s)==lantern::Existing::on);
    const auto saved=g.blocks;lantern::Session borrowed;equipment::Transform ground;
    check(borrowed.begin(api,g.s,ground)&&borrowed.borrowed());check(borrowed.finish(api));check(g.blocks==saved);
    check(create_calls==3&&stop_calls==1&&release_calls==3&&destroy_calls==3);
    g.put(g.at(33)+0x88,0x188u);check(api.existing(g.s)==lantern::Existing::off); // Retained, stopped native effects.
    g.put(g.at(33)+0x88,0x18au);check(api.existing(g.s)==lantern::Existing::off); // Inactive dispatch even if ending bit remains.
    g.put(g.at(33)+0x88,0x8au);g.put(g.at(33)+0x28,g.at(25));
    check(api.existing(g.s)==lantern::Existing::unknown);g.original_light();
    std::memcpy(g.blocks[31].data(),lantern::handheld_spot.data(),lantern::handheld_spot.size()+1);
    check(api.existing(g.s)==lantern::Existing::off);g.original_light(); // Spotlight is not base lamp light.
    std::memcpy(g.blocks[31].data(),"unknown_lantern_light\0",22);
    check(api.existing(g.s)==lantern::Existing::unknown);g.original_light();
    g.put(g.at(26)+8,g.at(14)+0x28);check(api.existing(g.s)==lantern::Existing::unknown);
    g.put(g.at(26)+8,g.at(12)+0x28);g.put(g.at(25)+0x238,1u);g.put(g.at(25)+0x230,g.at(32));
    check(api.existing(g.s)==lantern::Existing::unknown); // Subtree cycle.
    std::cout<<"PASS actual memory reader and native adapter: active versus retained stopped effects, runtime owner guard, handheld spotlight ignored, borrowed light untouched, native create/name/destroy order, absolute world pose, unique effect cleanup, expired ID / changed manager refusal and reference release\n";
}
