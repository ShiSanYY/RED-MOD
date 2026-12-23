#pragma once
#include "lantern_memory.hpp"
namespace lantern {
template<class Api> bool keep_hidden(Api& api,Lease<Model>& lease,const Model& model) {
    if(lease.active) {
        const auto& old=lease.original;
        if(old.component!=model.component||old.scene_id!=model.scene_id) {
            if(!lease.restore(api))return false;
        }else if(model.opacity==0.f)return true;
        else lease.active=false; // Preserve a new native opacity as the restore value.
    }
    return model.opacity==0.f||lease.hide(api,model);
}
enum class Transition { unrelated, rejected, hidden, failed };
// Called BEFORE the native socket store; pivot is still the old pose here.
template<class Api> Transition prepare_stow(Api& api,std::array<Lease<Model>,3>& leases,
    const Snapshot& s,Address entity,std::string_view incoming) {
    if(incoming!="Physics_ThighR_00_Socket"||entity!=s.models[0].entity)return Transition::unrelated;
    const auto current=pose(s.models[0].socket.data(),s.models[0].pivot.data());
    if(!s.models[0].record||current==Pose::unknown)return Transition::rejected;
    // Validate all targets before any write. Never follow a foreign wagon ring.
    for(unsigned i: {0u,2u}) {
        const auto& model=s.models[i];
        if(model.record&&(model.entity!=entity||!api.owns(model)))return Transition::rejected;
    }
    for(unsigned i: {0u,2u}) {
        const auto& model=s.models[i];
        if(model.record&&model.enabled&&!keep_hidden(api,leases[i],model))return Transition::failed;
    }
    return Transition::hidden;
}
}
