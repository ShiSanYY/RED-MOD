#pragma once
#include "meditation_lantern.hpp"
namespace lantern=meditation::lantern;
struct LanternApi {
    using InitCall=Address(*)(Address);
    using NameCall=void(*)(Address,const char*);
    using CreateCall=Address(*)(Address,Address*,const lantern::WorldPose*,Address);
    using EndCall=void(*)(Address,Address,bool,bool,bool,float);
    using ReleaseCall=Address(*)(Address*,const Address*);
    using DestroyCall=void(*)(Address);
    InitCall init=reinterpret_cast<InitCall>(image_base+0x2ec16b0);
    NameCall assign_name=reinterpret_cast<NameCall>(image_base+0x3a8220);
    CreateCall create_native=reinterpret_cast<CreateCall>(image_base+0x747790);
    EndCall end_native=reinterpret_cast<EndCall>(image_base+0x2ef49d0);
    ReleaseCall release=reinterpret_cast<ReleaseCall>(image_base+0x3835e0);
    DestroyCall destroy_params=reinterpret_cast<DestroyCall>(image_base+0x3aacf0);
    bool manager(Address& manager_out,Address& interface_out){
        EquipmentMemory m;Address service{},manager{},interface{},vt{},entry{},gate{},scene_system{};
        auto p=[&](Address at,Address& v){return m.read(at,&v,8)&&v>=0x10000&&v<0x800000000000ULL;};
        if(!p(image_base+0x6c29788,service)||!p(service+0x98,manager)||!p(manager+0x30,interface)
            ||!p(interface,vt)||vt!=image_base+0x5a7e530
            ||!p(vt+0x80,entry)||entry!=image_base+0x2ef1840
            ||!p(vt+0xa0,entry)||entry!=image_base+0x2ef49d0
            ||!p(interface+0x48,scene_system)||!p(interface+0x58,gate)||!p(gate+0x5a0,gate))return false;
        manager_out=manager;interface_out=interface;return true;
    }
    lantern::Existing existing(const equipment::Snapshot& s){
        EquipmentApi equipment_api;if(!equipment_api.owns(s,s.models[5],true))return lantern::Existing::unknown;
        EquipmentMemory m;return lantern::existing(m,image_base,s.models[5]);
    }
    bool capture(lantern::Handle& h){
        EquipmentMemory m;Address sub{};std::uint8_t dead{};
        if(!h.weak||!m.read(h.weak+8,&sub,8)||sub<0x10028||sub>=0x800000000000ULL
            ||!m.read(sub+0x15,&dead,1)||dead)return false;
        h.scene=sub-0x28;
        return m.read(h.scene+0x200,&h.scene_id,8);
    }
    bool alive(const lantern::Handle& h){
        if(!h.weak||!h.scene)return false;
        lantern::Handle current=h;return capture(current)&&current.scene==h.scene&&current.scene_id==h.scene_id;
    }
    bool create(const equipment::Snapshot& s,std::string_view preset,const lantern::WorldPose& pose,lantern::Handle& out){
        if(out.weak||!lantern::known(preset))return false;
        EquipmentApi equipment_api;if(!equipment_api.owns(s,s.models[5],true))return false;
        lantern::Handle h;if(!manager(h.manager,h.interface))return false;
        alignas(16) std::array<std::uint8_t,0x110> params{};
        const auto address=reinterpret_cast<Address>(params.data());
        init(address);
        struct Cleanup{Address at;DestroyCall call;~Cleanup(){call(at);}} cleanup{address,destroy_params};
        Address vt{};std::memcpy(&vt,params.data(),8);
        if(vt!=image_base+0x5a7ba68)return false;
        // Use the matching owned constant: never assume caller string_view is NUL terminated.
        const char* name=nullptr;
        for(auto candidate:lantern::presets)if(candidate==preset)name=candidate.data();
        assign_name(address+0x28,name);
        // Original 747790 wrapper passes true/true/null to manager slot 80.
        // WorldPose is 40 bytes in absolute coordinates; native 49C860 packs
        // world tiles. This creates a separate effect at the frozen lantern.
        create_native(h.manager,&h.weak,&pose,address);
        out=h;return capture(out);
    }
    bool dispose(lantern::Handle& h){
        if(!h.weak)return true;
        bool ok=true;
        if(alive(h)){
            Address manager_now{},interface_now{};
            if(manager(manager_now,interface_now)&&manager_now==h.manager&&interface_now==h.interface){
                // Original 440FFA ends an unattached effect with these flags.
                // It queues/dispatches only this scene; no actor/global stop.
                end_native(h.interface,h.scene,true,true,false,0.f);
            }else ok=false;
        }
        const Address empty{};release(&h.weak,&empty);h={};return ok;
    }
};
