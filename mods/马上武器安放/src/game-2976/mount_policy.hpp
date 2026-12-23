#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <string_view>
namespace mounted {
using Address=std::uintptr_t;
struct Transform {
    std::array<float,3> scale{1,1,1};
    std::array<float,4> rotation{0,0,0,1};
    std::array<float,3> position{};
    std::array<std::int16_t,2> tile{};
};
static_assert(sizeof(Transform)==44);
inline bool finite(const Transform& t){
    for(auto x:t.scale)if(!std::isfinite(x)||x<.01f||x>10.f)return false;
    for(auto x:t.position)if(!std::isfinite(x)||std::abs(x)>100000.f)return false;
    float n=0;for(auto x:t.rotation){if(!std::isfinite(x))return false;n+=x*x;}
    return std::abs(n-1.f)<.02f;
}
inline auto rotate(const std::array<float,4>& q,const std::array<float,3>& v){
    std::array<float,3> t={2*(q[1]*v[2]-q[2]*v[1]),2*(q[2]*v[0]-q[0]*v[2]),2*(q[0]*v[1]-q[1]*v[0])};
    return std::array<float,3>{v[0]+q[3]*t[0]+q[1]*t[2]-q[2]*t[1],v[1]+q[3]*t[1]+q[2]*t[0]-q[0]*t[2],v[2]+q[3]*t[2]+q[0]*t[1]-q[1]*t[0]};
}
inline auto multiply(const std::array<float,4>& a,const std::array<float,4>& b){
    return std::array<float,4>{a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],
        a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],
        a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]};
}
inline bool same_pose(const Transform& a,const Transform& b){
    if(!finite(a)||!finite(b))return false;
    for(unsigned i=0;i<3;++i){
        double d=double(a.position[i])-b.position[i]+(i==1?0.:1000.*(int(a.tile[i==0?0:1])-int(b.tile[i==0?0:1])));
        if(std::abs(d)>.004||std::abs(a.scale[i]-b.scale[i])>.0001)return false;
    }
    float s=0,o=0;for(unsigned i=0;i<4;++i){s+=std::pow(a.rotation[i]-b.rotation[i],2);o+=std::pow(a.rotation[i]+b.rotation[i],2);}
    return std::fmin(s,o)<.000001f;
}
struct Settings {float left=.24f,forward=.20f,height=1.65f,tilt=15.f,side=0.f,face=0.f;};
inline bool valid(const Settings& s){return std::isfinite(s.left)&&s.left>=.15f&&s.left<=1.2f
    &&std::isfinite(s.forward)&&s.forward>=-1.5f&&s.forward<=1.5f&&std::isfinite(s.height)&&s.height>=1.2f&&s.height<=2.8f
    &&std::isfinite(s.tilt)&&std::abs(s.tilt)<=60&&std::isfinite(s.side)&&std::abs(s.side)<=45
    &&std::isfinite(s.face)&&std::abs(s.face)<=180;}
inline bool placement(const Transform& horse,const Settings& s,Transform& out){
    if(!finite(horse)||!valid(s))return false;
    out={};out.scale=horse.scale;
    // 0.2.1 screenshot: horse-local -X is the visible right side, so +X is left.
    // 0.2.2 side view confirms -Z points toward the horse's head.
    // Blade width is local X, thickness Y, tip -Z. Turn the broad face toward
    // the horse (-X), then lean the hilt 15 degrees toward the head (-Z).
    const auto upright=multiply(std::array<float,4>{0,.7071067812f,0,.7071067812f},
                                std::array<float,4>{-.7071067812f,0,0,.7071067812f});
    constexpr float half_radians=3.14159265358979323846f/360.f;
    const auto lean=multiply(std::array<float,4>{0,0,std::sin(-s.side*half_radians),std::cos(s.side*half_radians)},
                             std::array<float,4>{std::sin(-s.tilt*half_radians),0,0,std::cos(s.tilt*half_radians)});
    const auto leaned=multiply(multiply(lean,upright),
                              std::array<float,4>{0,0,std::sin(s.face*half_radians),std::cos(s.face*half_radians)});
    out.rotation=multiply(horse.rotation,leaned);
    const auto offset=rotate(horse.rotation,{s.left*horse.scale[0],s.height*horse.scale[1],-s.forward*horse.scale[2]});
    for(unsigned i=0;i<3;++i){
        double world=horse.position[i]+offset[i]+(i==1?0.:1000.*horse.tile[i==0?0:1]);
        if(i!=1){double cell=std::floor((world+500.)/1000.);if(cell<INT16_MIN||cell>INT16_MAX)return false;
            out.tile[i==0?0:1]=std::int16_t(cell);world-=cell*1000.;}
        out.position[i]=float(world);
    }
    return finite(out);
}
enum class Pose {unknown,back,hand};
inline Pose pose(std::string_view socket,std::string_view pivot){
    if(socket=="Spine2_B_SubWeapon_Socket"&&pivot=="Spine2_B_SubWeapon_ChildSocket")return Pose::back;
    if(socket=="RHand_Socket"&&pivot=="Basic_ChildSocket")return Pose::hand;
    return Pose::unknown;
}
struct Model {
    Address actor{},control{},state{},map{},record{},reference{},component{},entity_ref{},entity{},parent_ref{},parent{};
    std::uint64_t scene_id{};
    std::uint32_t key{};
    std::array<std::uint32_t,2> sockets{};
    std::array<std::uint8_t,3> inherit{};
    Transform original{};
    Pose pose=Pose::unknown;
    bool visible{};
};
struct HorseNode {
    Address entity{},parent_ref{};std::uint64_t scene_id{};
    std::array<std::uint8_t,3> inherit{};Transform local{};
};
struct HorseHierarchy {std::array<HorseNode,8> nodes{};unsigned count{};};
struct Snapshot {Address player{},horse{},horse_root{};std::uint32_t horse_id{};Transform horse_pose;
    bool horse_needs_world{};HorseHierarchy horse_hierarchy{};std::array<Model,2> models;};
// A frame lease never writes sockets, parents, visibility, inventory or shared resources.
struct Lease {
    Model model{};Transform written{};bool active{};
    template<class Api> bool restore(Api& api){
        if(!active)return true;
        if(!api.alive(model)){active=false;return true;} // destroyed/replaced: do not dereference cached fields
        if(!api.matches(model,written)){
            // Only the exact native back-to-hand reset can release our remaining flags.
            if(!api.hand_off(model))return false;
            active=false;return true;
        }
        if(!api.inherit(model,model.inherit)||!api.local(model,model.original))return false;
        active=false;return true;
    }
    template<class Api> bool apply(Api& api,const Model& m,const Transform& target){
        if(active||!m.visible||m.pose!=Pose::back||!api.alive(m))return false;
        model=m;written=m.original;active=true;
        if(!api.inherit(m,{0,0,0})){restore(api);return false;}
        if(!api.world(m,target,written)){
            // Setter may have changed the local value before verification failed.
            // API returns its observed local value so restore can check ownership.
            restore(api);return false;
        }
        return true;
    }
};
struct Session {
    std::array<Lease,2> leases{};
    template<class Api> bool restore(Api& api){bool ok=true;for(auto& l:leases)ok=l.restore(api)&&ok;return ok;}
    template<class Api> bool apply(Api& api,const Snapshot& s,const Settings& settings){
        Transform target{};
        if(s.horse_needs_world||!placement(s.horse_pose,settings,target))return false;
        for(unsigned i=0;i<2;++i){const auto& m=s.models[i];
            if(!m.visible||m.pose!=Pose::back)continue;
            if(!leases[i].apply(api,m,target)){restore(api);return false;}
        }
        return true;
    }
};
}
