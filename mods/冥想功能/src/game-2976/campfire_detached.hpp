#pragma once
#include "campfire_lifetime.hpp"
namespace meditation::campfire {
// A detached scene is necessary before releasing our native descriptor lease.
// This does not claim the actor has left the manager or been deallocated.
template<class Read> bool detached(Read read,std::uintptr_t base,Identity id,std::uint32_t entity){
    using A=std::uintptr_t;A vt{},table{},transform{},field{};std::uint32_t actual{};std::uint16_t state{};
    if(!id.valid()||!entity||!read(id.reference,&vt,8)||vt!=base+0x5b1de20||
       !read(id.reference+0x60,&actual,4)||actual!=entity||!read(id.reference+0x5e,&state,2)||state!=0x20||
       !read(id.reference+0x68,&table,8)||!table||!read(table+0x1a0,&transform,8)||!transform||
       !read(transform,&vt,8)||vt!=base+0x5b2cf60||!read(transform+0x4e8,&field,8)||field)return false;
    return read(id.reference+0x60,&actual,4)&&actual==entity;
}
}
