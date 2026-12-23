#pragma once
#include "bone_follow.hpp"
#include "transition_ease.hpp"
#include <windows.h>
namespace mounted {
struct Memory {
    unsigned used{};
    bool read(Address a,void* out,std::size_t n){
        if(a<0x10000||!n||n>512||a>0x800000000000ULL-n||used+n>131072)return false;
        used+=unsigned(n);SIZE_T done{};
        return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(a),out,n,&done)&&done==n;
    }
};
struct NativeApi {
    Address base;
    bool blend(const Model& m,BlendState& out){Memory r;View<Memory> v{r,base};return blend_state(v,m,out);}
    bool curve(const Model& m,const BlendState& expected,unsigned char target){
        BlendState now;
        if(!blend(m,now)||now.holder!=expected.holder||now.children!=expected.children||now.leaves!=expected.leaves
           ||now.requests!=expected.requests||now.curve!=expected.curve)return false;
        SIZE_T done{};Memory r;unsigned char readback{};
        return WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(now.holder+0x4c),&target,1,&done)&&done==1
            &&r.read(now.holder+0x4c,&readback,1)&&readback==target;
    }
    bool bone_world(const Snapshot& snapshot,BoneBinding& binding,Transform& world,unsigned* reason=nullptr){
        Memory memory;View<Memory> view{memory,base};
        if(binding.root!=snapshot.horse_root||!binding.valid(view)){
            memory.used=0;
            if(!BoneBinding::find(view,snapshot.horse_root,binding,reason))return false;
        }
        // The observed LOD0, non-lazy path only reads the evaluated bone pose.
        using Get=bool(*)(Address,Transform*,Address);
        if(reason)*reason=11;
        if(!reinterpret_cast<Get>(base+0x2d2f130)(binding.descriptor,&world,binding.mesh)||!finite(world))return false;
        memory.used=0;return binding.valid(view,reason);
    }
    bool resolve_horse(Snapshot& snapshot){
        if(!snapshot.horse_needs_world)return true;
        Memory memory;View<Memory> view{memory,base};
        if(!view.same_horse_chain(snapshot.horse_hierarchy))return false;
        using Get=const Transform*(*)(Address,Transform*);
        Transform world{};
        if(reinterpret_cast<Get>(base+0x26d3840)(snapshot.horse_root,&world)!=&world||!finite(world)
           ||!view.same_horse_chain(snapshot.horse_hierarchy))return false;
        snapshot.horse_pose=world;snapshot.horse_needs_world=false;return true;
    }
    bool alive(const Model& m){Memory r;return View<Memory>{r,base}.alive(m);}
    bool enabled(const Model& m){Memory r;unsigned char value{};return alive(m)&&r.read(m.component+0x58,&value,1)&&value==1;}
    bool opacity_value(const Model& m,float& value){
        Memory r;return alive(m)&&r.read(m.component+0xf4,&value,4)
            &&std::isfinite(value)&&value>=0.f&&value<=1.f;
    }
    bool opacity(const Model& m,float value){
        float now{};if(!std::isfinite(value)||value<0.f||value>1.f||!opacity_value(m,now))return false;
        if(now==value)return true;
        // Native material setter already used by the lantern and meditation mods.
        using Set=void(*)(Address,const float*);
        reinterpret_cast<Set>(base+0x2d8c080)(m.component,&value);
        return opacity_value(m,now)&&now==value;
    }
    bool matches(const Model& m,const Transform& written){
        Memory r;Transform now{};std::array<std::uint8_t,3> flags{};
        return r.read(m.entity+0x1cc,&now,44)&&std::memcmp(&now,&written,44)==0
            &&r.read(m.entity+0x1a0,flags.data(),3)&&(flags==std::array<std::uint8_t,3>{}||flags==m.inherit);
    }
    bool hand_off(const Model& model){
        Memory memory;View<Memory> view{memory,base};
        if(model.pose!=Pose::back||model.inherit!=std::array<std::uint8_t,3>{1,1,1}||!view.alive(model))return false;
        std::array<char,240> label{},socket{},pivot{};std::array<std::uint32_t,2> keys{};
        std::array<std::uint8_t,3> flags{};Transform local{};
        if(!view.name(model.key,label)||std::string_view(label.data())!="CD_TwoHandWeapon_Sword"
           ||!view.read(model.entity+0x258,keys)||!view.name(keys[0],socket)||!view.name(keys[1],pivot)
           ||pose(socket.data(),pivot.data())!=Pose::hand||!view.read(model.entity+0x1cc,local)
           ||std::memcmp(&local,&View<Memory>::TransformIdentity,44)!=0
           ||!view.read(model.entity+0x1a0,flags)
           ||(flags!=std::array<std::uint8_t,3>{0,0,1}&&flags!=model.inherit))return false;
        if(flags==model.inherit)return true;
        // The native draw reset already supplied the hand-local identity. Keep it.
        SIZE_T done{};
        return WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(model.entity+0x1a0),model.inherit.data(),3,&done)
            &&done==3&&view.read(model.entity+0x1a0,flags)&&flags==model.inherit&&this->local(model,local);
    }
    bool inherit(const Model& m,std::array<std::uint8_t,3> flags){
        Memory r;std::array<std::uint8_t,3> now{};
        if(!r.read(m.entity+0x1a0,now.data(),3)||(now!=m.inherit&&now!=std::array<std::uint8_t,3>{}))return false;
        if(now==flags)return true;
        SIZE_T done{};
        return WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(m.entity+0x1a0),flags.data(),3,&done)&&done==3
            &&r.read(m.entity+0x1a0,now.data(),3)&&now==flags;
    }
    bool local(const Model& m,const Transform& target){
        using Call=void(*)(Address,const Transform*,bool,bool);
        reinterpret_cast<Call>(base+0x26d4f60)(m.entity,&target,false,true);
        Memory r;Transform now{};return r.read(m.entity+0x1cc,&now,44)&&std::memcmp(&now,&target,44)==0;
    }
    bool world(const Model& m,const Transform& target,Transform& stored){
        using Call=void(*)(Address,const Transform*,bool,bool);
        using Get=const Transform*(*)(Address,Transform*);
        reinterpret_cast<Call>(base+0x26d4b40)(m.entity,&target,false,true);
        Memory r;
        if(!r.read(m.entity+0x1cc,&stored,44)||!finite(stored))return false;
        Transform observed{};
        return reinterpret_cast<Get>(base+0x26d3840)(m.entity,&observed)==&observed&&same_pose(observed,target);
    }
};
}
