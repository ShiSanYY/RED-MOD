#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "meditation_equipment.hpp"
#include <stdexcept>
#include <iostream>
using Address=std::uintptr_t;
Address image_base{};
#include "sequence_equipment_api.hpp"
void check(bool b){if(!b)throw std::runtime_error("equipment native adapter failed");}
equipment::Model model;
unsigned world_calls{},local_calls{},visibility_calls{};
unsigned enable_calls{};
unsigned opacity_calls{};
void opacity_stub(Address component,const float* value){
    check(component==model.component&&std::isfinite(*value)&&*value>=0.f&&*value<=1.f);
    std::memcpy(reinterpret_cast<void*>(component+0xf4),value,4);++opacity_calls;
}
float socket_shift=.125f;
void world_stub(Address entity,const equipment::Transform* t,bool a,bool b){
    check(entity==model.entity&&!a&&b);
    const auto* bytes=reinterpret_cast<const unsigned char*>(entity);
    check(bytes[0x1a0]==0&&bytes[0x1a1]==0&&bytes[0x1a2]==0);
    auto local=*t;local.position[0]-=socket_shift;
    std::memcpy(reinterpret_cast<void*>(entity+0x1cc),&local,44);++world_calls;
}
const equipment::Transform* world_read_stub(Address entity,equipment::Transform* out){
    check(entity==model.entity);std::memcpy(out,reinterpret_cast<const void*>(entity+0x1cc),44);
    out->position[0]+=socket_shift;return out;
}
void enable_stub(Address component,const std::uint8_t* value){
    check(component==model.component&&*value<=1);*reinterpret_cast<std::uint8_t*>(component+0x58)=*value;++enable_calls;
}
void local_stub(Address entity,const equipment::Transform* t,bool a,bool b){
    check(entity==model.entity&&!a&&b);
    const auto* bytes=reinterpret_cast<const unsigned char*>(entity);
    check(bytes[0x1a0]==1&&bytes[0x1a1]==1&&bytes[0x1a2]==1);
    std::memcpy(reinterpret_cast<void*>(entity+0x1cc),t,44);++local_calls;
}
void visibility_stub(Address record,std::uint32_t bit,bool hidden,bool independent,Address state){
    check(record==model.record&&bit==2&&state==0x123400);
    auto& mask=*reinterpret_cast<std::uint32_t*>(model.parameters+0x158);
    auto& flags=*reinterpret_cast<std::uint32_t*>(model.render_state+0x1f8);
    mask=(mask&~2u)|(hidden?2u:0u);flags=(flags&~1u)|unsigned(independent);++visibility_calls;
}
int main(){
    alignas(16) std::array<unsigned char,0x300> entity{},parameters{},render{};
    entity.fill(0x5a);model.entity=reinterpret_cast<Address>(entity.data());model.inherit={1,1,1};
    alignas(16) std::array<unsigned char,0x300> component{};model.component=reinterpret_cast<Address>(component.data());
    model.parameters=reinterpret_cast<Address>(parameters.data());model.render_state=reinterpret_cast<Address>(render.data());model.record=0x543210;
    std::memcpy(entity.data()+0x1a0,model.inherit.data(),3);
    auto before=entity;
    EquipmentApi api;api.world_call=world_stub;api.read_world_call=world_read_stub;api.local_call=local_stub;api.visibility_call=visibility_stub;
    api.enable_call=enable_stub;component[0x58]=1;auto component_before=component;
    check(api.enabled(model,false)&&enable_calls==1);check(api.enabled(model,false)&&enable_calls==1);
    for(unsigned i=0;i<component.size();++i)check(component[i]==(i==0x58?0:component_before[i]));
    check(api.enabled(model,true)&&enable_calls==2&&component==component_before);
    component[0x58]=2;check(!api.enabled(model,false)&&enable_calls==2&&component[0x58]==2);component[0x58]=1;
    api.opacity_call=opacity_stub;float initial_alpha=.65f;
    std::memcpy(component.data()+0xf4,&initial_alpha,4);component_before=component;
    check(api.opacity(model,0.f)&&opacity_calls==1);check(api.opacity(model,0.f)&&opacity_calls==1);
    for(unsigned i=0;i<component.size();++i)if(i<0xf4||i>=0xf8)check(component[i]==component_before[i]);
    check(api.opacity(model,initial_alpha)&&opacity_calls==2&&component==component_before);
    check(!api.opacity(model,NAN)&&!api.opacity(model,-1.f)&&!api.opacity(model,1.01f)&&opacity_calls==2);
    float invalid_alpha=NAN;std::memcpy(component.data()+0xf4,&invalid_alpha,4);
    check(!api.opacity(model,0.f)&&opacity_calls==2);std::memcpy(component.data()+0xf4,&initial_alpha,4);
    check(api.freeze(model,true));
    for(unsigned i=0;i<entity.size();++i)check(entity[i]==(i>=0x1a0&&i<0x1a3?0:before[i]));
    equipment::Transform target;target.position={12,300,25};target.tile={-7,5};
    equipment::Transform stored;
    check(api.world(model,target,stored)&&world_calls==1);
    check(std::memcmp(&stored,&target,44)!=0); // Non-identity own socket is valid.
    for(unsigned i=0;i<240;++i)check(api.fixed(model,stored,target));
    socket_shift+=.01f;check(!api.fixed(model,stored,target));socket_shift-=.01f;
    auto shifted=target;shifted.position[0]+=.01f;check(!api.fixed(model,stored,shifted));
    auto* pose=reinterpret_cast<equipment::Transform*>(entity.data()+0x1cc);
    pose->position[0]+=.0001f;check(!api.fixed(model,stored,target));*pose=stored;
    auto equivalent=target;equivalent.position[0]+=1000;--equivalent.tile[0];
    for(auto& f:equivalent.rotation)f=-f;
    check(equipment::same_world_pose(target,equivalent));
    equivalent.rotation={0,0,1,0};check(!equipment::same_world_pose(target,equivalent));
    equivalent=target;equivalent.position[0]=NAN;check(!equipment::same_world_pose(target,equivalent));
    check(world_calls==1);entity[0x1a1]=1;check(!api.fixed(model,stored,target));
    before=entity;check(!api.freeze(model,true)&&entity==before); // Reject partial foreign inheritance.
    entity[0x1a1]=0;check(api.freeze(model,false)&&api.local(model,model.original)&&local_calls==1);
    for(unsigned i=0;i<3;++i)check(entity[0x1a0+i]==1);
    auto& mask=*reinterpret_cast<std::uint32_t*>(parameters.data()+0x158);
    auto& flags=*reinterpret_cast<std::uint32_t*>(render.data()+0x1f8);
    equipment::Snapshot snapshot;snapshot.state=0x123400;
    mask=0x82;flags=0x40;
    check(api.hidden(snapshot,model,true,true)&&visibility_calls==1&&mask==0x82&&flags==0x41);
    check(api.hidden(snapshot,model,true,true)&&visibility_calls==1);
    check(api.hidden(snapshot,model,true,false)&&visibility_calls==2&&mask==0x82&&flags==0x40);
    check(api.hidden(snapshot,model,false,true)&&visibility_calls==3&&mask==0x80&&flags==0x41);
    equipment::Model invalid=model;invalid.entity=1;check(!api.freeze(invalid,true));
    std::cout<<"PASS actual Windows memory adapter: separate socket-local/world poses, changed local/socket/world rejection, equivalent world encoding, exact 3-byte scope, native argument/order/readback, no frame pose writes, visibility and restoration\n";
}
