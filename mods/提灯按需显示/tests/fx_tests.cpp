#include "lantern_fx.hpp"
#include <vector>
#include <cstdio>
#include <cstdlib>
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"failed line %d\n",__LINE__);std::exit(1);}}while(0)
using namespace lantern;
struct Blob {std::array<unsigned char,0x400> bytes{};Address addr(){return Address(bytes.data());}template<class T>void put(unsigned off,T v){std::memcpy(bytes.data()+off,&v,sizeof(v));}};
struct Memory {std::vector<Blob*> blocks;bool read(Address a,void* out,std::size_t n){for(auto* b:blocks)if(a>=b->addr()&&a+n<=b->addr()+b->bytes.size()){std::memcpy(out,(void*)a,n);return true;}return false;}};
struct Api {Memory& m;Address base;unsigned sets{};bool fail{};bool owns(const fx::Effect& e){return fx::owns(m,base,e);}bool value(const fx::Effect& e,std::uint8_t& v){return owns(e)&&m.read(e.component+0x58,&v,1);}bool set(const fx::Effect& e,std::uint8_t v){if(fail||!owns(e))return false;std::memcpy((void*)(e.component+0x58),&v,1);++sets;return true;}};
int main(){
 Blob component,ref,entity,entityref,children,child,parentref,components,effect,effectref,wrapper,name;
 Memory m{{&component,&ref,&entity,&entityref,&children,&child,&parentref,&components,&effect,&effectref,&wrapper,&name}};Address base=0x140000000;
 component.put(0,base+0x5b4c508);ref.put(8,component.addr()+0x28);component.put(0x60,entityref.addr());entityref.put(8,entity.addr()+0x28);entity.put(0,base+0x557e0c0);entity.put(0x200,std::uint64_t(10));
 Model lamp{};lamp.component=component.addr();lamp.reference=ref.addr();lamp.entity_reference=entityref.addr();lamp.entity=entity.addr();lamp.scene_id=10;
 entity.put(0x230,children.addr());entity.put(0x238,1u);children.put(0,child.addr());child.put(0,base+0x557e0c0);child.put(0x200,std::uint64_t(11));child.put(0x80,parentref.addr());parentref.put(8,entity.addr()+0x28);
 child.put(0x210,components.addr());child.put(0x218,1u);components.put(0,effect.addr());effect.put(0,base+0x5b96800);effect.put(0x60,effectref.addr());effectref.put(8,child.addr()+0x28);effect.put(0xd0,wrapper.addr());wrapper.put(0,name.addr());effect.put(0x58,std::uint8_t(1));
 std::strcpy((char*)name.bytes.data(),"fx_lamp_a__fire2.action.effect");std::array<fx::Effect,16> effects{};unsigned n{};Api api{m,base};fx::Tracker tracker;
 for(unsigned round=0;round<1000;++round){
  CHECK(fx::read(m,base,lamp,effects,n)&&n==1&&effects[0].enabled==1);auto before=api.sets;CHECK(tracker.hide(api,effects,n)&&api.sets==before+1);
  for(unsigned frame=0;frame<10;++frame){CHECK(fx::read(m,base,lamp,effects,n)&&n==1&&effects[0].enabled==0);CHECK(tracker.hide(api,effects,n)&&api.sets==before+1);}
  CHECK(tracker.restore(api)&&api.sets==before+2);CHECK(tracker.restore(api)&&api.sets==before+2);
 }
 effect.put(0x58,std::uint8_t(0));CHECK(fx::read(m,base,lamp,effects,n)&&tracker.hide(api,effects,n)&&tracker.restore(api));CHECK(effect.bytes[0x58]==0);
 effect.put(0x58,std::uint8_t(1));std::strcpy((char*)name.bytes.data(),"fx_lamp_a__spot1.action.effect");CHECK(fx::read(m,base,lamp,effects,n)&&n==0);
 std::strcpy((char*)name.bytes.data(),"fx_lamp_a__fire1.action.effect");auto light_before=effect.bytes;auto light_sets=api.sets;CHECK(fx::read(m,base,lamp,effects,n)&&n==0);CHECK(tracker.hide(api,effects,n)&&tracker.restore(api));CHECK(effect.bytes==light_before&&api.sets==light_sets);
 std::strcpy((char*)name.bytes.data(),"foreign_fire.action.effect");CHECK(fx::read(m,base,lamp,effects,n)&&n==0);
 std::strcpy((char*)name.bytes.data(),"fx_lamp_a__fire2.action.effect");CHECK(fx::read(m,base,lamp,effects,n)&&n==1);CHECK(tracker.hide(api,effects,n));auto before=api.sets;
 child.put(0x200,std::uint64_t(12));CHECK(tracker.restore(api)&&api.sets==before);child.put(0x200,std::uint64_t(11));effect.put(0x58,std::uint8_t(1));
 parentref.put(8,child.addr()+0x28);CHECK(!fx::read(m,base,lamp,effects,n));parentref.put(8,entity.addr()+0x28);
 CHECK(fx::read(m,base,lamp,effects,n));api.fail=true;CHECK(!tracker.hide(api,effects,n));api.fail=false;CHECK(tracker.restore(api));
 std::puts("PASS fire2 only; fire1 lights untouched; 1000 raise/stow cycles; no per-frame restarts; original off/spot/foreign/replaced effects preserved; failure recovery");
}
