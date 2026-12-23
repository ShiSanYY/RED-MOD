#pragma once
#include "mount_memory.hpp"
#include <atomic>
namespace mounted {
struct DrawClock {Address leaf{},resource{};std::uint32_t request{};float current{},duration{};};
// Same read-only upper-channel chain used by the build-2850 firearm reader.
// Never advance a clock or submit a replacement animation.
template<class Memory> bool draw_clock(View<Memory>& v,const Model& model,DrawClock& out){
    Address member{},owner{},substate{},ref{},receiver{},player{},indirect{},holder{},leaf{};
    if(!v.alive(model)||!v.ptr(model.control+0x130,member)||!v.ptr(member,owner)
       ||!v.ptr(owner+8,substate)||!v.ptr(substate+0x50,ref)||!v.weak(ref,receiver)
       ||!v.ptr(receiver+0x200,player)||!v.ptr(player+0x1c8,indirect)
       ||!v.ptr(indirect+8,holder)||!v.ptr(holder+0x38,leaf))return false;
    std::array<Address,4> seen{};bool found=false;
    for(unsigned i=0;i<seen.size();++i){
        for(unsigned j=0;j<i;++j)if(seen[j]==leaf)return false;
        seen[i]=leaf;Address vt{},query{};
        if(!v.ptr(leaf,vt)||!v.ptr(vt+0x38,query))return false;
        if(vt==v.base+0x5b628b0&&query==v.base+0x2e6d1b0){found=true;break;}
        if(query!=v.base+0x2e67300||!v.ptr(leaf+0x98,leaf))return false;
    }
    if(!found)return false;
    std::array<unsigned char,0xc2> bytes{},fresh{};
    Address resource{},wrapper{},chars{};std::array<char,192> name{};
    if(!v.read(leaf+0x50,bytes)||bytes[0]||bytes[0x41]
       ||!v.ptr(leaf+0x68,resource)||!v.ptr(resource+0x18,wrapper)||!v.ptr(wrapper,chars)
       ||!v.read(chars,name)||!std::memchr(name.data(),0,name.size())
       ||std::string_view(name.data())!="character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_out_00.paa")return false;
    DrawClock c{leaf,resource};
    std::memcpy(&c.request,bytes.data()+0x90,4);std::memcpy(&c.duration,bytes.data()+0xa0,4);
    std::memcpy(&c.current,bytes.data()+0xb0,4);
    if(c.request==0xffffffffu||!std::isfinite(c.current)||!std::isfinite(c.duration)
       ||c.duration<1.f||c.duration>2.5f||c.current<0||c.current>c.duration+.1f
       ||!v.read(leaf+0x50,fresh)||fresh!=bytes||!v.is(holder+0x38,seen[0])||!v.alive(model))return false;
    out=c;return true;
}
inline float draw_alpha(float current,float duration){
    const float t=std::fmax(0.f,std::fmin(1.f,2.f*current/duration));
    return t*t*(3.f-2.f*t);
}
// Keep the material in its fading state across native frame evaluation.
// Repeated 1 -> alpha -> 1 changes also toggle the native material mode;
// restore only at socket events, completion, or interruption.
class DrawFade {
    Model owner_{},back_{};DrawClock clock_{};
    float original_{},written_{},progress_{};bool leased_{},active_{},armed_{};
    unsigned pending_{};
    static bool same(const Model& a,const Model& b){return a.actor==b.actor&&a.component==b.component
        &&a.reference==b.reference&&a.entity==b.entity&&a.scene_id==b.scene_id;}
public:
    std::atomic<unsigned> writes{},foreign_writes{};
    template<class Api> bool restore(Api& api){
        if(!leased_)return true;
        if(!api.alive(owner_)){leased_=false;active_=armed_=false;return true;}
        float now{};
        if(!api.opacity_value(owner_,now))return false;
        if(now!=written_){leased_=false;active_=armed_=false;++foreign_writes;return true;}
        if(api.opacity(owner_,original_)){leased_=false;return true;}
        return false;
    }
    void cancel(){active_=armed_=false;pending_=0;}
    template<class Api> bool apply(Api& api,const Model& model,const DrawClock* clock){
        bool own_hidden=false;
        if(leased_){
            if(!same(owner_,model)||!api.alive(owner_)){const bool ok=restore(api);cancel();return ok;}
            float now{};if(!api.opacity_value(owner_,now))return false;
            if(now!=written_){leased_=false;cancel();++foreign_writes;return true;}
            own_hidden=written_==0.f&&api.enabled(model);
        }
        auto stop=[&](){const bool ok=restore(api);cancel();return ok;};
        if(model.pose==Pose::back){if(!restore(api))return false;back_=model;armed_=model.visible;active_=false;pending_=0;return true;}
        if(model.pose!=Pose::hand||(!model.visible&&!own_hidden))return stop();
        // Socket events precede the new clock. Hide that initial hand-local
        // frame too, with a bounded wait so a missing clock cannot leave it hidden.
        if(!clock){
            if(active_||!armed_||!same(back_,model)||++pending_>12)return stop();
            if(!leased_){owner_=model;if(!api.opacity_value(model,original_)||original_<=0.f)return stop();}
            written_=0.f;leased_=true;++writes;return api.opacity(model,0.f);
        }
        if(!std::isfinite(clock->current)||!std::isfinite(clock->duration)||clock->duration<=0.f
           ||clock->current<0.f)return stop();
        const float progress=clock->current/clock->duration;
        if(active_&&(!same(owner_,model)||clock->leaf!=clock_.leaf||clock->resource!=clock_.resource
           ||clock->request!=clock_.request||progress<progress_))return stop();
        if(!active_){
            if(!armed_||!same(back_,model)||progress>=.5f)return stop();
            armed_=false;owner_=model;clock_=*clock;active_=true;
            if(!leased_&&(!api.opacity_value(model,original_)||original_<=0.f))return stop();
        }
        progress_=progress;
        if(progress>=.5f)return stop();
        written_=original_*draw_alpha(clock->current,clock->duration);
        // Retain a lease even if native readback fails, so cleanup can retry.
        leased_=true;++writes;return api.opacity(model,written_);
    }
};
}
