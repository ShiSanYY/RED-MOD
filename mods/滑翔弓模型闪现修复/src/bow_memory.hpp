#pragma once
#include "bow_policy.hpp"
#include <array>
#include <cstdint>
#include <cstring>
namespace backbow {
using Address=std::uintptr_t;
struct Model {
    Address record{},reference{},component{},entity_reference{},entity{},root{};
    std::uint64_t scene_id{};
    float opacity{};
    std::uint8_t enabled{};
    std::array<char,64> socket{},pivot{};
};
struct Snapshot { Address actor{},state{},map{},root{}; std::array<Model,7> models{}; };
// Ported from the accepted 2850 equipment reader; no sword/shield requirement.
template<class M> bool weak(M& m,Address ref,Address& object) {
    Address sub{};std::uint8_t dead{};
    if(!m.read(ref+8,&sub,8)||sub<0x10028||sub>=0x800000000000ULL
       ||!m.read(sub+0x15,&dead,1)||dead)return false;
    object=sub-0x28;return true;
}
template<class M> bool name(M& m,Address base,std::uint32_t key,std::array<char,64>& out) {
    Address pool{},strings{},chars{};std::uint32_t count{};std::uint16_t len{};
    if(!m.read(base+0x6b52e30,&pool,8)||!m.read(pool+0x54,&count,4)||count>0x30000||key>=count
       ||!m.read(pool+0x58,&strings,8)||!m.read(strings+key*16,&chars,8)
       ||!m.read(strings+key*16+12,&len,2)||!len||len>=out.size()
       ||!m.read(chars,out.data(),len+1)||out[len])return false;
    return std::strlen(out.data())==len;
}
template<class M> bool identity(M& m,Address base,const Model& s) {
    Address v{},entity{};std::uint64_t id{};
    return weak(m,s.reference,v)&&v==s.component&&m.read(v,&v,8)&&v==base+0x5a33e40
        &&m.read(s.component+0x60,&v,8)&&v==s.entity_reference
        &&weak(m,s.entity_reference,entity)&&entity==s.entity&&m.read(entity,&v,8)&&v==base+0x546f4c0
        &&m.read(entity+0x200,&id,8)&&id==s.scene_id;
}
template<class M> bool read(M& m,Address base,Snapshot& out) {
    Snapshot s{};Address world{},actors{},user{},table{},control{},member{},owner{},sub{},rows{},v{},rootref{};
    auto p=[&](Address at,Address& to){return m.read(at,&to,8)&&to>=0x10000&&to<0x800000000000ULL;};
    if(!p(base+0x6c2d9f0,world)||!p(world+0x30,actors)||!p(actors+0x58,user)||!p(user+0xd8,s.actor)
       ||!p(s.actor,v)||v!=base+0x54778f8||!p(s.actor+0x68,table)||!p(table+0x40,control)
       ||!p(control+8,v)||v!=s.actor||!p(control+0x130,member)||!p(member,owner)||!p(owner+8,sub))return false;
    s.state=sub-0x28;
    std::uint32_t count{};
    if(!p(s.state,v)||v!=base+0x5a28090||!p(s.state+0x60,rootref)||!weak(m,rootref,s.root)
       ||!p(s.root,v)||v!=base+0x546f4c0||!p(s.state+0xa0,s.map)||!p(s.map+0x58,rows)
       ||!m.read(s.map+0x60,&count,4)||!count||count>64)return false;
    for(unsigned i=0;i<count;++i) {
        struct Row{std::uint32_t key,pad;Address value;} row{};
        std::array<char,64> label{};
        if(!m.read(rows+i*16,&row,16))return false;
        if(!name(m,base,row.key,label))continue;
        constexpr std::array<std::string_view,7> parts={"CD_MainWeapon_Bow","CD_MainWeapon_Quiver","CD_MainWeapon_Quiver_Arw","CD_MainWeapon_Quiver_Arw_01","CD_MainWeapon_Quiver_Arw_02","CD_MainWeapon_Quiver_Arw_03","CD_MainWeapon_Arw"};
        unsigned index=parts.size();for(unsigned j=0;j<parts.size();++j)if(parts[j]==label.data())index=j;
        if(index==parts.size())continue;
        auto& a=s.models[index];if(a.record)return false;a.record=row.value;a.root=s.root;
        Address alt{},templ{},parentref{},parent{};std::array<std::uint32_t,2> sockets{};
        if(!m.read(row.value+0x78,&alt,8)||alt||!p(row.value+0x28,a.reference)||!weak(m,a.reference,a.component)
           ||!p(a.component+0x60,a.entity_reference)||!weak(m,a.entity_reference,a.entity)
           ||!m.read(row.value+0x30,&templ,8)||a.entity+0x28==templ
           ||!p(a.entity+0x80,parentref)||!weak(m,parentref,parent)||parent!=s.root
           ||!m.read(a.entity+0x200,&a.scene_id,8)||!identity(m,base,a)
           ||!m.read(a.entity+0x258,sockets.data(),8)||!name(m,base,sockets[0],a.socket)||!name(m,base,sockets[1],a.pivot)
           ||!m.read(a.component+0x58,&a.enabled,1)||a.enabled>1
           ||!m.read(a.component+0xf4,&a.opacity,4)||!std::isfinite(a.opacity)||a.opacity<0||a.opacity>1)return false;
    }
    if(!s.models[0].record||!p(user+0xd8,v)||v!=s.actor||!p(control+0x130,v)||v!=member
       ||!p(owner+8,v)||v!=sub||!p(s.state+0xa0,v)||v!=s.map||!p(s.map+0x58,v)||v!=rows)return false;
    std::uint32_t again{};if(!m.read(s.map+0x60,&again,4)||again!=count)return false;
    for(const auto& a:s.models)if(a.record&&!identity(m,base,a))return false;
    // Arrow components may share the quiver entity.
    // Component identity must be distinct; entity identity may be shared.
    for(unsigned i=0;i<s.models.size();++i)for(unsigned j=0;j<i;++j)
        if(s.models[i].record&&s.models[j].record&&s.models[i].component==s.models[j].component)return false;
    out=s;return true;
}
}
