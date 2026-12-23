#pragma once
#include "campfire_prepare.hpp"
#include <cmath>

namespace meditation::campfire::prepare {
// Retained form of the preparation path verified by test 03. The native
// descriptor owns its configuration and output actor lease. Non-copyable:
// copying the bytes would duplicate references without incrementing them.
class Descriptor {
    Api api_;
    alignas(16) std::array<std::byte,0x5a0> bytes_{};
    bool constructed_{},ready_{};
public:
    explicit Descriptor(Api api):api_(api){}
    Descriptor(const Descriptor&)=delete;
    Descriptor& operator=(const Descriptor&)=delete;
    Descriptor(Descriptor&&)=delete;
    Descriptor& operator=(Descriptor&&)=delete;
    ~Descriptor(){reset();}
    void reset(){
        if(constructed_){api_.destroy(bytes_.data());constructed_=false;ready_=false;}
    }
    void* get(){return ready_?bytes_.data():nullptr;}
    std::uint32_t prepare(void* field,const Transform& transform,std::uint32_t initial_state){
        if(constructed_ || !field || !api_.construct || !api_.destroy || !api_.uuid ||
           !api_.initialize || !api_.validate || !api_.read)return 0xffffffffu;
        for(float value:transform.position)if(!std::isfinite(value))return 0xffffffffu;
        api_.construct(bytes_.data(),0,15);constructed_=true;
        Address vt{},config{},config_vt{};
        std::memcpy(&vt,bytes_.data(),8);std::memcpy(&config,bytes_.data()+0xe0,8);
        if(vt!=api_.descriptor_vtable || !config || !api_.read(config,&config_vt,8) ||
           config_vt!=api_.configuration_vtable){if(api_.phase)api_.phase("descriptor_layout_rejected");return 0xffffffffu;}
        std::array<std::byte,16> uuid{},origin{};
        api_.uuid(uuid.data());
        std::uint32_t error=0xffffffffu;
        api_.initialize(bytes_.data()+0xc8,&error,field,
            "/object/cd_gimmick/00_common/craft/gimmick_craft_cook_campfire_05.prefab",
            uuid.data(),origin.data(),0,&transform,"");
        if(error){if(api_.phase)api_.phase("prefab_initialization_failed");return error;}
        std::uint16_t ordinal{};std::memcpy(&ordinal,bytes_.data()+0xd0,2);
        if(ordinal!=0x321c){if(api_.phase)api_.phase("prefab_ordinal_rejected");return 0xffffffffu;}
        // Only our newly allocated configuration is modified. Native common
        // application copies +21c to the new gimmick component +278.
        std::memcpy(reinterpret_cast<void*>(config+0x21c),&initial_state,4);
        error=0xffffffffu;api_.validate(bytes_.data(),&error);
        ready_=error==0;if(error&&api_.phase)api_.phase("native_validation_failed");return error;
    }
    // Read only after native batch creation returns. This does not transfer or
    // release ownership: the descriptor continues to hold the native lease.
    Address actor()const{
        Address value{};
        if(ready_ && bytes_[0x20]!=std::byte{})std::memcpy(&value,bytes_.data()+0x18,8);
        return value;
    }
};
}
