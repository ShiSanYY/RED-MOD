#pragma once
#include "lantern_memory.hpp"
namespace lantern::fx {
struct Effect {Address component{},reference{},scene{},lamp{};std::uint64_t id{};std::uint8_t enabled{};};
// fire1 contains the native light emitters; only fire2 is the visual flame.
inline bool target(std::string_view n){return n=="fx_lamp_a__fire2.action.effect";}
template<class M> bool owns(M& m,Address base,const Effect& e){
 Address v{},scene{},parent{};std::uint64_t id{};
 return m.read(e.component,&v,8)&&v==base+0x5b969f8
  &&m.read(e.component+0x60,&v,8)&&v==e.reference&&weak(m,e.reference,scene)&&scene==e.scene
  &&m.read(scene+0x200,&id,8)&&id==e.id&&m.read(scene+0x80,&v,8)&&weak(m,v,parent)&&parent==e.lamp;
}
template<class M> bool read(M& m,Address base,const Model& lamp,std::array<Effect,16>& out,unsigned& used){
 used=0;Address rows{};unsigned count{};
 if(!identity(m,base,lamp)||!m.read(lamp.entity+0x230,&rows,8)||!m.read(lamp.entity+0x238,&count,4)||count>16)return false;
 for(unsigned i=0;i<count;++i){Address scene{},components{},v{};unsigned n{};
  if(!m.read(rows+i*8,&scene,8)||!m.read(scene,&v,8)||v!=base+0x557e120
   ||!m.read(scene+0x210,&components,8)||!m.read(scene+0x218,&n,4)||n>8)return false;
  for(unsigned j=0;j<n;++j){Effect e{};e.scene=scene;e.lamp=lamp.entity;Address wrapper{},chars{};
   if(!m.read(components+j*8,&e.component,8)||!m.read(e.component,&v,8))return false;
   if(v!=base+0x5b969f8)continue;
   if(!m.read(e.component+0xd0,&wrapper,8)||!m.read(wrapper,&chars,8))return false;
   std::array<char,192> name{};if(!m.read(chars,name.data(),name.size()))return false;
   const char* end=static_cast<const char*>(std::memchr(name.data(),0,name.size()));if(!end)return false;
   if(!target({name.data(),std::size_t(end-name.data())}))continue;
   if(used==out.size()||!m.read(e.component+0x60,&e.reference,8)||!m.read(scene+0x200,&e.id,8)
    ||!m.read(e.component+0x58,&e.enabled,1)||e.enabled>1||!owns(m,base,e))return false;
   for(unsigned k=0;k<used;++k)if(out[k].component==e.component)return false;
   out[used++]=e;
  }
 }
 return identity(m,base,lamp);
}
struct Lease {Effect effect{};bool active{};};
struct Tracker {
 std::array<Lease,16> leases{};
 template<class Api> bool restore(Api& api,Lease& l){
  if(!l.active)return true;
  if(!api.owns(l.effect)){l={};return true;}
  std::uint8_t now{};if(!api.value(l.effect,now))return false;
  if(now==0&&!api.set(l.effect,l.effect.enabled))return false;
  l={};return true;
 }
 template<class Api> bool restore(Api& api){bool ok=true;for(auto& l:leases)if(!restore(api,l))ok=false;return ok;}
 template<class Api> bool hide(Api& api,const std::array<Effect,16>& effects,unsigned count){
  if(count>effects.size())return false;
  for(auto& l:leases)if(l.active){bool present=false;
   for(unsigned i=0;i<count;++i)if(effects[i].component==l.effect.component&&effects[i].id==l.effect.id)present=true;
   if(!present&&!restore(api,l))return false;
  }
  for(unsigned i=0;i<count;++i){const auto& e=effects[i];if(!e.enabled)continue;
   Lease* slot=nullptr;
   for(auto& l:leases)if(l.active&&l.effect.component==e.component&&l.effect.id==e.id){slot=&l;break;}
   if(!slot)for(auto& l:leases)if(!l.active){slot=&l;break;}
   if(!slot||!api.owns(e))return false;
   if(!slot->active)*slot={e,true};
   if(!api.set(e,0))return false;
  }
  return true;
 }
};
}
