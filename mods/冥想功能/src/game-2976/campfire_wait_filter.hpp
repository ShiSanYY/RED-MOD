#pragma once
#include "campfire_save_guard.hpp"
namespace meditation::campfire {
template<class Read> bool exclude_wait_cleanup(Read read,std::uintptr_t base,std::uintptr_t caller,
                                               std::uintptr_t status,const SaveGuard& ownership){
    std::uintptr_t vt{},actor{};std::uint32_t entity{};
    return caller==base+0x287be95&&read(status,&vt,8)&&vt==base+0x5b203f0&&
        read(status+8,&actor,8)&&actor&&read(actor+0x60,&entity,4)&&ownership.suppress(actor,entity);
}
}
