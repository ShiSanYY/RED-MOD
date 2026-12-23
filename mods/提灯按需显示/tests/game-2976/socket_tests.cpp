#include "lantern_transition.hpp"
#include "safetyhook.hpp"
#include <cstdio>
#include <cstdlib>
#undef NDEBUG
#include <cassert>
extern "C" {unsigned socket_frame(void*,unsigned);extern unsigned char socket_store[],socket_observe[];}
using namespace lantern;
std::array<unsigned char,0x280> entity{};
Snapshot snap{};std::array<Lease<Model>,3> leases{};
struct Api {
    std::array<float,3> alpha{1,0,1};unsigned fail_index=99;bool replaced=false;
    bool owns(const Model& m){return !replaced&&m.component>=1&&m.component<=3&&m.scene_id==7;}
    bool value(const Model& m,float& v){if(!owns(m))return false;v=alpha[m.component-1];return true;}
    bool opacity(const Model& m,float v){if(!owns(m)||m.component-1==fail_index)return false;alpha[m.component-1]=v;return true;}
}api;
unsigned calls{},observed{};bool use_hide=true;
void reset(){
    snap={};leases={};api={};
    for(unsigned i=0;i<3;++i){auto& m=snap.models[i];m.record=100+i;m.component=1+i;m.scene_id=7;
        m.entity=Address(entity.data());m.opacity=i==1?0.f:1.f;m.enabled=1;
        std::strcpy(m.socket.data(),"LHand_Lantern_Socket");std::strcpy(m.pivot.data(),"Hand_L_ChildSocket");}
    unsigned old=17;std::memcpy(entity.data()+0x258,&old,4);
}
void before(safetyhook::Context& c){
    assert(c.rcx==Address(entity.data())&&c.rax==23&&(c.rflags&0x40));
    unsigned old{};std::memcpy(&old,entity.data()+0x258,4);assert(old==17);++calls;
    assert(prepare_stow(api,leases,snap,c.rcx,"Physics_ThighR_00_Socket")==Transition::hidden);
}
void observe(safetyhook::Context& c){
    unsigned key{};std::memcpy(&key,entity.data()+0x258,4);
    assert(key==23&&c.rax==23&&(c.rflags&0x40));++observed;
    assert(api.alpha[0]==(use_hide?0.f:1.f)&&api.alpha[2]==(use_hide?0.f:1.f));
}
int main(){
    const unsigned char original[]={0x89,0x81,0x58,0x02,0,0};
    assert(!std::memcmp(socket_store,original,6));
    for(unsigned order=0;order<2;++order){
        auto a=safetyhook::MidHook::create(socket_store,before,safetyhook::MidHook::StartDisabled);
        auto b=safetyhook::MidHook::create(socket_observe,observe,safetyhook::MidHook::StartDisabled);
        assert(a&&b&&a->original_bytes().size()==6);
        if(order){assert(b->enable());assert(a->enable());}else{assert(a->enable());assert(b->enable());}
        for(unsigned n=0;n<10000;++n){reset();assert(socket_frame(entity.data(),23)==23);
            for(auto& lease:leases)assert(lease.restore(api));assert(api.alpha[0]==1&&api.alpha[2]==1&&api.alpha[1]==0);}
        assert(a->disable());use_hide=false;reset();assert(socket_frame(entity.data(),23)==23);use_hide=true;
        assert(b->disable());assert(!std::memcmp(socket_store,original,6));
    }
    assert(calls==20000&&observed==20002);
    reset();assert(prepare_stow(api,leases,snap,123,"Physics_ThighR_00_Socket")==Transition::unrelated);
    assert(prepare_stow(api,leases,snap,snap.models[0].entity,"LHand_Lantern_Socket")==Transition::unrelated);
    snap.models[2].entity=123;assert(prepare_stow(api,leases,snap,snap.models[0].entity,"Physics_ThighR_00_Socket")==Transition::rejected);
    assert(api.alpha[0]==1);reset();api.replaced=true;
    assert(prepare_stow(api,leases,snap,snap.models[0].entity,"Physics_ThighR_00_Socket")==Transition::rejected);
    reset();std::strcpy(snap.models[0].pivot.data(),"unknown");
    assert(prepare_stow(api,leases,snap,snap.models[0].entity,"Physics_ThighR_00_Socket")==Transition::rejected);
    reset();api.fail_index=2;assert(prepare_stow(api,leases,snap,snap.models[0].entity,"Physics_ThighR_00_Socket")==Transition::failed);
    api.fail_index=99;for(auto& lease:leases)assert(lease.restore(api));assert(api.alpha[0]==1&&api.alpha[2]==1);
    reset();api.alpha[0]=snap.models[0].opacity=.4f;
    assert(prepare_stow(api,leases,snap,snap.models[0].entity,"Physics_ThighR_00_Socket")==Transition::hidden);
    for(auto& lease:leases)assert(lease.restore(api));assert(api.alpha[0]==.4f);
    std::puts("PASS exact native socket store; hide BEFORE commit; 20000 calls/two hook orders; args/flags/return/store and restoration; old-phase failure reproduced; foreign/replaced/unknown/partial failure/native alpha");
}
