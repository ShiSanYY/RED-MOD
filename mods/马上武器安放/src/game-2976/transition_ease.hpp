#pragma once
#include "mount_memory.hpp"
#include <atomic>
namespace mounted {
struct BlendState {
    Address holder{};std::array<Address,2> children{},leaves{};
    std::array<std::uint32_t,2> requests{};
    unsigned char curve{},state{};float duration{},progress{},weight{};
    bool relevant{};
};
template<class Memory> bool blend_state(View<Memory>& v,const Model& model,BlendState& out){
    Address member{},owner{},sub{},ref{},receiver{},player{},indirect{};BlendState b;
    if(!v.alive(model)||!v.ptr(model.control+0x130,member)||!v.ptr(member,owner)||!v.ptr(owner+8,sub)
       ||!v.ptr(sub+0x50,ref)||!v.weak(ref,receiver)||!v.ptr(receiver+0x200,player)
       ||!v.ptr(player+0x1c8,indirect)||!v.ptr(indirect+8,b.holder)||!v.type(b.holder,0x5b62828))return false;
    std::array<unsigned,2> clips{};
    for(unsigned i=0;i<2;++i){
        Address resource{},wrapper{},chars{};std::array<char,192> text{};
        if(!v.ptr(b.holder+0x38+i*8,b.children[i])||!v.type(b.children[i],0x5b625f0)
           ||!v.ptr(b.children[i]+0x98,b.leaves[i])||!v.type(b.leaves[i],0x5b628b0)
           ||!v.read(b.leaves[i]+0xe0,b.requests[i])||b.requests[i]==0xffffffffu
           ||!v.ptr(b.leaves[i]+0x68,resource)||!v.ptr(resource+0x18,wrapper)||!v.ptr(wrapper,chars)
           ||!v.read(chars,text)||!std::memchr(text.data(),0,text.size()))return false;
        std::string_view name(text.data());
        if(name=="character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_out_00.paa")clips[i]=1;
        if(name=="character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_mask_std_idle_00.paa")clips[i]=2;
        if(name=="character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_in_00.paa")clips[i]=3;
    }
    b.relevant=(clips[0]==2&&clips[1]==1)||(clips[0]==3&&clips[1]==2);
    if(!v.read(b.holder+0x4c,b.curve)||!v.read(b.holder+0x4d,b.state)
       ||!v.read(b.holder+0x50,b.duration)||!v.read(b.holder+0x54,b.progress)||!v.read(b.holder+0x5c,b.weight)
       ||!std::isfinite(b.duration)||!std::isfinite(b.progress)||!std::isfinite(b.weight)
       ||b.progress<0||b.progress>1||b.weight<0||b.weight>1
       ||!v.is(b.holder+0x38,b.children[0])||!v.is(b.holder+0x40,b.children[1])||!v.alive(model))return false;
    out=b;return true;
}
// Only change the native interpolation curve, at a zero-weight transition.
// Native duration, clocks, poses, masks and socket events remain authoritative.
class TransitionEase {
    Model owner_{};BlendState saved_{};bool active_{};
    static bool same(const BlendState& a,const BlendState& b){return a.holder==b.holder&&a.children==b.children&&a.leaves==b.leaves&&a.requests==b.requests;}
public:
    std::atomic<unsigned> starts{},completed{},abandoned{};
    template<class Api> bool clear(Api& api){
        if(!active_)return true;
        BlendState b;
        if(!api.blend(owner_,b)){if(api.alive(owner_))return false;active_=false;return true;}
        if(same(b,saved_)&&b.curve==8){if(!api.curve(owner_,b,30))return false;}
        active_=false;return true;
    }
    template<class Api> bool apply(Api& api,const Model& model){
        BlendState b;
        if(!api.blend(model,b))return clear(api);
        if(active_){
            if(model.actor!=owner_.actor||!same(b,saved_)||b.curve!=8){++abandoned;active_=false;return true;}
            if(!b.relevant||b.state!=2||b.progress>=1){++completed;return clear(api);}
            return true;
        }
        // Do not alter an already-progressing or foreign transition.
        if(!b.relevant||b.curve!=30||b.state!=2||b.progress!=0.f||b.weight!=0.f
           ||b.duration<.1f||b.duration>.6f)return true;
        owner_=model;saved_=b;active_=true;
        if(!api.curve(model,b,8))return false;
        ++starts;return true;
    }
};
}
