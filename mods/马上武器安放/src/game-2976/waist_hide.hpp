#pragma once
#include "mount_memory.hpp"
#include <atomic>
namespace mounted {
struct WaistModel {Model model{};bool waist{};};
using WaistModels=std::array<WaistModel,2>;
// Reuse the validated Kliff/horse identity gate without requiring a secondary
// sword. Main sword and sheath are optional and selected by exact slot names.
template<class Memory> bool waist_snapshot(View<Memory>& v,WaistModels& out){
    Snapshot mounted;WaistModels result{};
    if(!v.snapshot(mounted,false))return false;
    Address table{},control{},state{},rootref{},root{},map{},rows{};std::uint32_t count{};
    if(!v.ptr(mounted.player+0x68,table)||!v.ptr(table+0x40,control)||!v.model_root(control,state,rootref,root)
       ||!v.ptr(state+0xa0,map)||!v.ptr(map+0x58,rows)||!v.read(map+0x60,count)||count>64)return false;
    for(unsigned i=0;i<count;++i){
        std::array<Address,2> row{};std::array<char,240> label{},socket{},pivot{};
        if(!v.read(rows+i*16,row)||!v.name(std::uint32_t(row[0]),label))return false;
        const std::string_view text(label.data());
        const unsigned index=text=="CD_MainWeapon_Sword_R"?0:text=="CD_MainWeapon_Sword_IN_R"?1:2;
        if(index==2)continue;
        auto& entry=result[index];auto& m=entry.model;if(m.record)return false;
        m.actor=mounted.player;m.control=control;m.state=state;m.map=map;m.record=row[1];m.key=std::uint32_t(row[0]);
        m.parent=root;m.parent_ref=rootref;unsigned char enabled{};float opacity{};
        if(!v.is(m.record+0x78,0)||!v.ptr(m.record+0x28,m.reference)||!v.weak(m.reference,m.component)
           ||!v.type(m.component,0x5b4c6c0)||!v.ptr(m.component+0x60,m.entity_ref)||!v.weak(m.entity_ref,m.entity)
           ||!v.type(m.entity,0x557e120)||!v.is(m.entity+0x80,rootref)||!v.read(m.entity+0x200,m.scene_id)
           ||!v.read(m.entity+0x258,m.sockets)||!v.name(m.sockets[0],socket)||!v.name(m.sockets[1],pivot)
           ||!v.read(m.entity+0x1a0,m.inherit)||!v.read(m.entity+0x1cc,m.original)
           ||!v.read(m.component+0x58,enabled)||enabled>1||!v.read(m.component+0xf4,opacity)
           ||!std::isfinite(opacity)||opacity<0||opacity>1||!v.alive(m))return false;
        entry.waist=enabled&&std::string_view(socket.data())=="Pelvis_L_Socket"
            &&std::string_view(pivot.data())=="Pelvis_L_ChildSocket"
            &&m.inherit==std::array<std::uint8_t,3>{1,1,1}
            &&std::memcmp(&m.original,&View<Memory>::TransformIdentity,sizeof(Transform))==0;
        m.visible=enabled&&opacity>0;
    }
    if(result[0].model.record&&result[1].model.record&&result[0].model.component==result[1].model.component)return false;
    for(const auto& entry:result)if(entry.model.record&&!v.alive(entry.model))return false;
    out=result;return true;
}
class WaistHide {
    struct Lease {Model owner{};float original{};bool active{};};
    std::array<Lease,2> leases_{};
    static bool same(const Model& a,const Model& b){return a.actor==b.actor&&a.component==b.component&&a.reference==b.reference
        &&a.entity==b.entity&&a.scene_id==b.scene_id&&a.record==b.record;}
    template<class Api> bool release(Api& api,Lease& lease){
        if(!lease.active)return true;
        if(!api.alive(lease.owner)){lease.active=false;return true;}
        float now{};if(!api.opacity_value(lease.owner,now))return false;
        if(now!=0.f){lease.active=false;++foreign;return true;}
        if(!api.opacity(lease.owner,lease.original))return false;
        lease.active=false;++restores;return true;
    }
public:
    std::atomic<unsigned long long> hides{},restores{},foreign{};
    Address actor() const {for(const auto& l:leases_)if(l.active)return l.owner.actor;return 0;}
    template<class Api> bool restore(Api& api){bool ok=true;for(auto& l:leases_)if(!release(api,l))ok=false;return ok;}
    template<class Api> bool apply(Api& api,const WaistModels& models){
        for(unsigned i=0;i<2;++i){auto& l=leases_[i];const auto& entry=models[i];const auto& m=entry.model;
            if(l.active){
                if(!m.record||!entry.waist||!same(l.owner,m)){if(!release(api,l))return false;}
                else {float now{};if(!api.opacity_value(l.owner,now))return false;
                    if(now==0.f)continue;
                    // Leave any foreign opacity change alone for this frame.
                    l.active=false;++foreign;continue;}
            }
            if(!m.record||!entry.waist||!m.visible||!api.alive(m))continue;
            float original{};if(!api.opacity_value(m,original))return false;if(original<=0.f)continue;
            l={m,original,true};++hides;
            if(!api.opacity(m,0.f))return false; // Retain ownership for failed-readback cleanup.
        }
        return true;
    }
};
}
