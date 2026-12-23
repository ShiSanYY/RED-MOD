#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace meditation::campfire::prepare {
using Address = std::uintptr_t;
struct Transform {
    float scale[3]{1,1,1};
    float rotation[4]{0,0,0,1};
    float position[3]{};
};
static_assert(sizeof(Transform)==0x28);
struct Api {
    void* (*construct)(void*,Address,std::uint8_t){};
    void (*destroy)(void*){};
    void* (*uuid)(void*){};
    void* (*initialize)(void*,std::uint32_t*,void*,const char*,const void*,const void*,
                        std::uint32_t,const Transform*,const char*){};
    void* (*validate)(void*,std::uint32_t*){};
    bool (*read)(Address,void*,std::size_t){};
    void (*phase)(const char*){};
    Address descriptor_vtable{},configuration_vtable{};
};
struct Result {
    std::uint32_t error{0xffffffffu};
    std::uint16_t ordinal{0xffff};
    bool constructed{},initialized{},validated{},released{};
};
// Only constructs a detached description. Deliberately has no batch-create,
// save, actor-registration or state-changing API. Execution must be on the
// original native creation thread, with its field reference already held.
inline Result run(const Api& api, void* field) {
    Result result;
    if(!field || !api.construct || !api.destroy || !api.uuid || !api.initialize ||
       !api.validate || !api.read || !api.phase || !api.descriptor_vtable ||
       !api.configuration_vtable) return result;
    alignas(16) std::array<std::byte,0x5a0> descriptor{};
    api.phase("construct_begin");
    api.construct(descriptor.data(),0,15); // Native enum SummonGimmick; NOT a no-save guarantee.
    result.constructed=true;
    struct Release {
        const Api& api; void* descriptor; Result& result;
        ~Release(){api.phase("release_begin");api.destroy(descriptor);
                   result.released=true;api.phase("release_complete");}
    };
    // Keep result-return outside the lease scope so released is observed even
    // when the compiler does not elide the return value copy.
    {
        Release release{api,descriptor.data(),result};
        Address vt{},configuration{},configuration_vt{};
        std::memcpy(&vt,descriptor.data(),8);
        std::memcpy(&configuration,descriptor.data()+0xe0,8);
        if(vt==api.descriptor_vtable && configuration &&
           api.read(configuration,&configuration_vt,8) && configuration_vt==api.configuration_vtable) {
            std::array<std::byte,16> id{},origin{};
            const Transform transform{};
            api.uuid(id.data());
            api.phase("initialize_begin");
            result.error=0xffffffffu;
            api.initialize(descriptor.data()+0xc8,&result.error,field,
                "/object/cd_gimmick/00_common/craft/gimmick_craft_cook_campfire_05.prefab",
                id.data(),origin.data(),0,&transform,"");
            std::memcpy(&result.ordinal,descriptor.data()+0xd0,2);
            result.initialized=result.error==0 && result.ordinal==0x321c;
            if(result.initialized) {
                api.phase("validate_begin");
                result.error=0xffffffffu;
                api.validate(descriptor.data(),&result.error);
                result.validated=result.error==0;
            }
        }
    }
    return result;
}
}
