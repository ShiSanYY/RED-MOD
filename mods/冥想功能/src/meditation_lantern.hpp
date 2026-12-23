#pragma once
#include "meditation_equipment.hpp"

namespace meditation::lantern {
using equipment::Address;
// Actual live component names from the original lantern in PID32448.
// cdfx_com_lamp_* are EffectInfo keys, not resources for the scene FX API.
inline constexpr std::array<std::string_view,2> presets={
    "fx_lamp_a__fire1.action.effect", "fx_lamp_a__fire2.action.effect"};
inline constexpr std::string_view handheld_spot="fx_lamp_a__spot1.action.effect";
inline bool known(std::string_view name){for(auto preset:presets)if(name==preset)return true;return false;}
// Original runtime starts emitter processing with bit 1 (+88 |= 0x82),
// clears bit 1 after ending emitters, and treats bit 8 as inactive dispatch.
// +24 is a transform dirty field, NOT a lamp switch; never use or write it.
inline bool emitting(std::uint32_t flags){return (flags&2)!=0&&(flags&0x104)==0;}
enum class Existing { unknown, off, on };
struct WorldPose {
    std::array<float,3> scale{};
    std::array<float,4> rotation{};
    std::array<float,3> position{};
};
static_assert(sizeof(WorldPose)==40);
inline bool world_pose(const equipment::Transform& in,WorldPose& out){
    if(!equipment::finite(in))return false;
    out={in.scale,in.rotation,in.position};
    out.position[0]+=1000.f*in.tile[0];out.position[2]+=1000.f*in.tile[1];
    for(auto f:out.position)if(!std::isfinite(f)||std::abs(f)>100000.f)return false;
    return true;
}
struct Handle {Address weak{},scene{},manager{},interface{};std::uint64_t scene_id{};};

inline bool emission_pose(const equipment::Snapshot& s,const equipment::Transform& pose,WorldPose& out){
    if(!world_pose(pose,out))return false;
    const auto& b=s.models[5].bounds;
    std::array<float,3> center{};
    for(unsigned i=0;i<3;++i){
        if(!std::isfinite(b[i])||!std::isfinite(b[i+3])||b[i+3]<b[i]||b[i+3]-b[i]>2.f)return false;
        center[i]=(b[i]+b[i+3])*.5f*pose.scale[i];
    }
    center=equipment::rotate(pose.rotation,center);
    for(unsigned i=0;i<3;++i)out.position[i]+=center[i];
    // The lantern mesh is Z-axis authored; the flame effect is upright in Y.
    constexpr float half_sqrt=.70710678118f;
    out.rotation=equipment::multiply(pose.rotation,{half_sqrt,0,0,half_sqrt});
    return true;
}

// Count only effects directly under the live lantern subtree. No actor-wide
// name scanning, global switches or writes. Unknown topology refuses creation.
template<class Memory> Existing existing(Memory& m,Address base,const equipment::Model& lamp){
    if(!lamp.entity)return Existing::unknown;
    struct Node{Address scene,parent;unsigned depth;};
    std::array<Node,25> nodes{};nodes[0]={lamp.entity,0,0};unsigned end=1;
    auto p=[&](Address at,Address& v){return m.read(at,&v,8)&&v>=0x10000&&v<0x800000000000ULL;};
    bool found=false,unrecognized=false;
    for(unsigned i=0;i<end;++i){const auto node=nodes[i];Address rows{},v{};std::uint32_t count{};std::uint8_t dead{};
        if(!m.read(node.scene+0x3d,&dead,1)||dead)return Existing::unknown;
        if(node.parent){Address parent_ref{},sub{};
            if(!p(node.scene+0x80,parent_ref)||!p(parent_ref+8,sub)||sub!=node.parent+0x28)return Existing::unknown;
            if(!m.read(node.scene+0x218,&count,4)||count>8)return Existing::unknown;
            if(count&&!p(node.scene+0x210,rows))return Existing::unknown;
            for(unsigned j=0;j<count;++j){Address component{};
                if(!p(rows+j*8,component)||!p(component,v))return Existing::unknown;
                if(v!=base+0x5a7b358)continue;
                Address ref{},sub{},name_object{},chars{};
                if(!p(component+0x60,ref)||!p(ref+8,sub)||sub!=node.scene+0x28
                    ||!p(component+0xd0,name_object)||!p(name_object,chars))return Existing::unknown;
                std::array<char,192> text{};unsigned n=0;
                for(;n<text.size();++n){if(!m.read(chars+n,&text[n],1))return Existing::unknown;
                    if(!text[n])break;if(text[n]<32||text[n]>126)return Existing::unknown;}
                if(n==text.size())return Existing::unknown;
                const auto name=std::string_view(text.data(),n);
                if(name==handheld_spot)continue; // Read/ignore it; never create a handheld spotlight.
                if(!known(name)){unrecognized=true;continue;}
                Address runtime{},owner{},runtime_vt{};std::uint32_t flags{};
                if(!p(component+0x250,runtime)||!p(runtime,runtime_vt)||runtime_vt!=base+0x5a9bb08
                    ||!p(runtime+0x28,owner)||owner!=component||!m.read(runtime+0x88,&flags,4))return Existing::unknown;
                found=found||emitting(flags);
            }
        }
        if(!m.read(node.scene+0x238,&count,4)||count>16)return Existing::unknown;
        if(count&&(node.depth>=4||!p(node.scene+0x230,rows)))return Existing::unknown;
        for(unsigned j=0;j<count;++j){Address child{};if(!p(rows+j*8,child)||end==nodes.size())return Existing::unknown;
            for(unsigned k=0;k<end;++k)if(nodes[k].scene==child)return Existing::unknown;
            nodes[end++]={child,node.scene,node.depth+1};}
    }
    // Unrecognized lantern effects may be another native lighting preset.
    // Never infer "off" from a name mismatch and stack a second light.
    return unrecognized?Existing::unknown:(found?Existing::on:Existing::off);
}

class Session {
    std::array<Handle,presets.size()> handles_{};bool active_{},borrowed_{};
public:
    bool active()const{return active_;}
    bool borrowed()const{return borrowed_;}
    template<class Api> bool finish(Api& api){
        bool ok=true;for(auto& h:handles_)if(h.weak){if(!api.dispose(h))ok=false;}
        handles_={};active_=borrowed_=false;return ok;
    }
    template<class Api> bool begin(Api& api,const equipment::Snapshot& s,const equipment::Transform& pose){
        if(active_||!s.models[5].record)return false;
        WorldPose world{};if(!emission_pose(s,pose,world))return false;
        const auto state=api.existing(s);if(state==Existing::unknown)return false;
        if(state==Existing::on){active_=borrowed_=true;return true;}
        // One original light plus one flame; a partial failure rolls back both.
        for(unsigned i=0;i<presets.size();++i)
            if(!api.create(s,presets[i],world,handles_[i])){finish(api);return false;}
        active_=true;return true;
    }
    template<class Api> bool hold(Api& api){
        if(!active_)return false;
        for(const auto& h:handles_)if(h.weak&&!api.alive(h)){finish(api);return false;}
        return true;
    }
};
}
