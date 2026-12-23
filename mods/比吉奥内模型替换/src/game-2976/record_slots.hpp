#pragma once
#include <cstdint>
#include <cstddef>
namespace bijiaonei {
// Build 2850: NaturalPipeline a2 uses 0x10; a3 and Attach input use 0x70.
template<class Read, class Visit>
bool record_slots(std::uintptr_t list, std::size_t stride, Read read, Visit visit) {
    std::uintptr_t data{}; unsigned count{};
    if ((stride!=0x10 && stride!=0x70) || !list ||
        !read(list,&data,sizeof(data)) || !read(list+8,&count,sizeof(count)) ||
        count>64 || (count && (data<0x10000 || data>0x800000000000ULL-count*stride))) return false;
    for(unsigned i=0;i<count;++i) visit(data+i*stride);
    return true;
}
}
