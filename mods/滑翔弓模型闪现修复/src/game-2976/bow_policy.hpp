#pragma once
#include <cmath>
#include <string_view>
namespace backbow {
inline bool on_back(std::string_view socket,std::string_view pivot) {
    return socket=="Spine2_B_RangeWeapon_Socket" && pivot=="Spine2_B_RangeWeapon_ChildSocket";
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
