#pragma once
#include "mount_memory.hpp"
#include "frame_trace.hpp"
namespace mounted {
// No setters/getters with engine side effects: only copy observed local state.
template<class M> void capture_phase(View<M>& v,PhaseTrace& queue,const Model& model,
    unsigned phase,unsigned index,std::uint64_t tick,std::uint64_t frame){
    if(!model.entity||!v.alive(model))return;
    Transform local{};std::array<std::uint32_t,2> keys{};std::array<std::uint8_t,3> flags{};
    if(!v.read(model.entity+0x1cc,local)||!v.read(model.entity+0x258,keys)
       ||!v.read(model.entity+0x1a0,flags)||!v.alive(model))return;
    PhaseTrace::Record record{tick,frame,std::uint64_t(phase)|(std::uint64_t(index)<<32),model.entity,
        std::uint64_t(keys[0])|(std::uint64_t(keys[1])<<32),
        std::uint64_t(flags[0])|(std::uint64_t(flags[1])<<8)|(std::uint64_t(flags[2])<<16)};
    static_assert(sizeof(local)==44);std::memcpy(record.data()+6,&local,sizeof(local));queue.push(record);
    // Mesh local state is a different layer from its scene-object transform.
    // Preserve both to expose reset/propagation order, without inventing world poses.
    Transform mesh{};
    if(v.m.read(model.component+0x80,&mesh,40)&&v.alive(model)){
        record[2]=std::uint64_t(phase+16)|(std::uint64_t(index)<<32);
        std::memcpy(record.data()+6,&mesh,sizeof(mesh));queue.push(record);
    }
}
}
