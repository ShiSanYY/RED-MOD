#pragma once
#include <cmath>
#include <string_view>
namespace lantern {
enum class Pose { unknown, stowed, raised };
inline Pose pose(std::string_view socket,std::string_view pivot) {
    if(socket=="LHand_Lantern_Socket" && pivot=="Hand_L_ChildSocket")return Pose::raised;
    if(socket=="Physics_ThighR_00_Socket" && pivot=="Pelvis_R_ChildSocket")return Pose::stowed;
    return Pose::unknown;
}
// Only material opacity is leased. Mesh/bone components and all light emitters
// remain enabled, so hiding cannot stop the lantern's attachment controller.
template<class Model> struct Lease {
    Model original{}; bool active{};
    template<class Api> bool restore(Api& api) {
        if(!active)return true;
        if(!api.owns(original)){active=false;return true;} // Dead/replaced instance: never write it.
        float alpha{};
        if(!api.value(original,alpha))return false;
        if(alpha==0.f && !api.opacity(original,original.opacity))return false;
        active=false;return true; // A changed native value takes precedence.
    }
    template<class Api> bool hide(Api& api,const Model& model) {
        if(active || !std::isfinite(model.opacity) || model.opacity<=0.f || model.opacity>1.f)return false;
        if(!api.owns(model))return false;
        original=model;active=true;
        if(api.opacity(model,0.f))return true;
        restore(api);return false;
    }
};
}
