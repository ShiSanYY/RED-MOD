#pragma once
#include "mount_policy.hpp"
namespace mounted {
template<class Memory> struct View {
    Memory& m;Address base;unsigned stage{};Model diagnostic{};
    template<class T> bool read(Address a,T& v){return m.read(a,&v,sizeof(v));}
    bool ptr(Address a,Address& v){return read(a,v)&&v>=0x10000&&v<0x800000000000ULL;}
    bool is(Address a,Address wanted){Address v{};return read(a,v)&&v==wanted;}
    bool type(Address a,Address rva){return is(a,base+rva);}
    bool weak(Address ref,Address& obj){Address sub{};std::uint8_t dead{};
        if(!ptr(ref+8,sub)||sub<0x10028||!read(sub+0x15,dead)||dead)return false;obj=sub-0x28;return true;}
    bool name(std::uint32_t key,std::array<char,240>& out){Address pool{},rows{},chars{};std::uint32_t count{};std::uint16_t n{};
        if(!ptr(base+0x6c8cce8,pool)||!read(pool+0x54,count)||!count||count>0x30000||key>=count
            ||!ptr(pool+0x58,rows)||!ptr(rows+key*16,chars)||!read(rows+key*16+12,n)||!n||n>=out.size())return false;
        out={};return m.read(chars,out.data(),n+1)&&out[n]==0&&std::strlen(out.data())==n;
    }
    bool appearance(Address control,std::array<char,160>& out){Address holder{},str{},chars{};
        if(!ptr(control+0x40,holder)||!ptr(holder+0x38,str)||!ptr(str,chars)||!read(chars,out))return false;
        return std::memchr(out.data(),0,out.size())!=nullptr;
    }
    bool model_root(Address control,Address& state,Address& ref,Address& root){Address member{},owner{},sub{};
        if(!ptr(control+0x130,member)||!ptr(member,owner)||!ptr(owner+8,sub)||sub<0x10028)return false;
        state=sub-0x28;return type(state,0x5b409a0)&&ptr(state+0x60,ref)&&weak(ref,root)&&type(root,0x557e120);
    }
    bool alive(const Model& s){Address object{},ref{},table{},member{},owner{},rows{};std::uint32_t count{};std::uint64_t id{};
        if(!weak(s.reference,object)||object!=s.component||!type(object,0x5b4c6c0)
           ||!is(s.component+0x60,s.entity_ref)||!weak(s.entity_ref,object)||object!=s.entity||!type(object,0x557e120)
           ||!read(object+0x200,id)||id!=s.scene_id||!is(object+0x80,s.parent_ref)||!weak(s.parent_ref,object)||object!=s.parent
           ||!type(s.actor,0x5585c40)||!ptr(s.actor+0x68,table)||!is(table+0x40,s.control)||!is(s.control+8,s.actor)
           ||!ptr(s.control+0x130,member)||!ptr(member,owner)||!is(owner+8,s.state+0x28)
           ||!is(s.state+0xa0,s.map)||!ptr(s.map+0x58,rows)||!read(s.map+0x60,count)||count>64)return false;
        bool found=false;
        for(unsigned i=0;i<count;++i){std::array<Address,2> row{};if(!read(rows+i*16,row))return false;
            if(std::uint32_t(row[0])==s.key&&row[1]==s.record)found=true;}
        return found&&is(s.record+0x28,s.reference)&&is(s.record+0x78,0)&&read(s.entity+0x80,ref)&&ref==s.parent_ref;
    }
    bool horse_chain(Address entity,HorseHierarchy& out){
        HorseHierarchy result{};
        for(unsigned depth=0;depth<result.nodes.size();++depth){
            for(unsigned i=0;i<depth;++i)if(result.nodes[i].entity==entity)return false;
            auto& node=result.nodes[depth];node.entity=entity;
            std::array<std::uint32_t,2> sockets{};
            if(!type(entity,0x557e120)||!read(entity+0x80,node.parent_ref)
               ||!read(entity+0x200,node.scene_id)||!read(entity+0x1a0,node.inherit)
               ||!read(entity+0x1cc,node.local)||!finite(node.local)
               ||!read(entity+0x258,sockets)||sockets!=std::array<std::uint32_t,2>{})return false;
            for(auto value:node.inherit)if(value>1)return false;
            result.count=depth+1;
            if(!node.parent_ref){out=result;return true;}
            if(!weak(node.parent_ref,entity))return false;
        }
        return false; // Cyclic, socket-driven or overly deep hierarchies remain unsupported.
    }
    bool same_horse_chain(const HorseHierarchy& expected){
        if(!expected.count)return false;
        HorseHierarchy now{};if(!horse_chain(expected.nodes[0].entity,now)||now.count!=expected.count)return false;
        for(unsigned i=0;i<now.count;++i){const auto& a=now.nodes[i];const auto& b=expected.nodes[i];
            if(a.entity!=b.entity||a.parent_ref!=b.parent_ref||a.scene_id!=b.scene_id||a.inherit!=b.inherit
               ||std::memcmp(&a.local,&b.local,sizeof(Transform)))return false;
        }
        return true;
    }
    bool snapshot(Snapshot& out,bool equipment=true){
        stage=1;diagnostic={};
        Snapshot s{};Address world{},manager{},user{},table{},control{},hierarchy{},array{},horse_table{},horse_control{},state{},rootref{},root{};
        std::uint32_t parent{},capacity{},horse_id{};std::array<char,160> path{};
        if(!ptr(base+0x6d69190,world)||!ptr(world+0x30,manager)||!type(manager,0x55b62c8)
           ||!ptr(manager+0x58,user)||!type(user,0x55b59f0)||!ptr(user+0xd8,s.player)||!type(s.player,0x5585c40)
           ||!ptr(s.player+0x68,table)||!ptr(table+0x40,control)||!type(control,0x55b5460)||!is(control+8,s.player)
           ||!appearance(control,path)||std::string_view(path.data()).find("/cd_phm_macduff/")==std::string_view::npos
           ||!ptr(table+55*8,hierarchy)||!type(hierarchy,0x5578bb8)||!is(hierarchy+8,s.player)||!read(hierarchy+0x1c,parent)
           ||(parent&0xf0000000u)!=0xb0000000u||!ptr(manager+0x128,array)||!read(manager+0x134,capacity)
           ||!capacity||capacity>4096)return false;
        // This is an object array, not an ID-indexed table. Slot order changes on reload.
        stage=2;
        Address horse_slot{};
        for(unsigned i=0;i<capacity;++i){Address candidate{};std::uint32_t id{};
            if(!read(array+i*8,candidate))return false;
            if(candidate<0x10000||candidate>=0x800000000000ULL||!type(candidate,0x5585c40)
               ||!read(candidate+0x60,id)||id!=parent)continue;
            s.horse=candidate;horse_slot=array+i*8;break;
        }
        if(!s.horse||!ptr(s.horse+0x68,horse_table)||!ptr(horse_table+0x40,horse_control)||!type(horse_control,0x55b5460)
           ||!is(horse_control+8,s.horse)||!appearance(horse_control,path)
           ||!std::string_view(path.data()).starts_with("character/appearance/4_riding/cd_r0002_00_horse/"))return false;
        Address hs{},hr{};
        stage=3;
        Address horse_parent{};
        if(!model_root(horse_control,hs,hr,s.horse_root)||!read(s.horse_root+0x80,horse_parent)
           ||!read(s.horse_root+0x1cc,s.horse_pose)||!finite(s.horse_pose)
           ||!model_root(control,state,rootref,root))return false;
        if(horse_parent){
            if(!horse_chain(s.horse_root,s.horse_hierarchy))return false;
            s.horse_needs_world=true;
        }
        Address map{},rows{};std::uint32_t count{};
        stage=4;
        if(!ptr(state+0xa0,map)||!ptr(map+0x58,rows)||!read(map+0x60,count)||!count||count>64)return false;
        for(unsigned i=0;equipment&&i<count;++i){std::array<Address,2> row{};std::array<char,240> label{};
            if(!read(rows+i*16,row)||!name(std::uint32_t(row[0]),label))return false;
            auto text=std::string_view(label.data());unsigned index=text=="CD_TwoHandWeapon_Sword"?0:text=="CD_TwoHandWeapon_Sword_IN"?1:2;
            if(index==2)continue;
            auto& model=s.models[index];if(model.record)return false;
            stage=10+index;
            model.actor=s.player;model.control=control;model.state=state;model.map=map;model.record=row[1];model.key=std::uint32_t(row[0]);
            model.parent=root;model.parent_ref=rootref;
            std::uint8_t enabled{};float opacity{};
            if(!is(model.record+0x78,0)||!ptr(model.record+0x28,model.reference)||!weak(model.reference,model.component)
               ||!type(model.component,0x5b4c6c0)||!ptr(model.component+0x60,model.entity_ref)||!weak(model.entity_ref,model.entity)
               ||!type(model.entity,0x557e120)||!is(model.entity+0x80,rootref)||!read(model.entity+0x200,model.scene_id)
               ||!read(model.entity+0x258,model.sockets)||!read(model.entity+0x1a0,model.inherit)||model.inherit!=std::array<std::uint8_t,3>{1,1,1}
               ||!read(model.entity+0x1cc,model.original)||std::memcmp(&model.original,&TransformIdentity,sizeof(Transform))!=0
               ||!read(model.component+0x58,enabled)||enabled>1||!read(model.component+0xf4,opacity)||!std::isfinite(opacity)){diagnostic=model;return false;}
            diagnostic=model;stage=20+index;
            std::array<char,240> socket{},pivot{};
            if(!name(model.sockets[0],socket)||!name(model.sockets[1],pivot))return false;
            model.pose=pose(socket.data(),pivot.data());model.visible=enabled&&opacity>0.f;
            if(model.pose==Pose::unknown||(index==1&&model.pose!=Pose::back))return false;
        }
        if(equipment&&(!s.models[0].record||!s.models[1].record||s.models[0].entity==s.models[1].entity))return false;
        stage=30;
        if(!is(horse_slot,s.horse)||!read(s.horse+0x60,horse_id)||horse_id!=parent||!is(user+0xd8,s.player)||!is(manager+0x128,array)||!read(hierarchy+0x1c,horse_id)||horse_id!=parent)return false;
        if(equipment)for(const auto& model:s.models)if(!alive(model))return false;
        if(!is(s.horse_root+0x80,horse_parent)
           ||(s.horse_needs_world&&!same_horse_chain(s.horse_hierarchy)))return false;
        s.horse_id=parent;out=s;stage=0;return true;
    }
    static inline constexpr Transform TransformIdentity{};
};
}
