#include "waist_hide.hpp"
#include <iostream>
#undef NDEBUG
#include <cassert>
using namespace mounted;
struct Api {
 std::array<float,4> values{1.f,.65f,.85f,.45f};bool live=true,fail=false,read_fail=false;unsigned writes{};
 bool alive(const Model&){return live;}
 bool opacity_value(const Model& m,float& out){out=values[m.component-1];return live&&!read_fail;}
 bool opacity(const Model& m,float value){if(fail)return false;values[m.component-1]=value;++writes;return true;}
};
WaistModels models(){WaistModels rows{};for(unsigned i=0;i<2;++i){
 auto& m=rows[i].model;m.actor=10;m.component=i+1;m.reference=20+i;m.entity=30+i;m.scene_id=40+i;m.record=50+i;m.visible=true;rows[i].waist=true;
}return rows;}
int main(){
 for(unsigned n=0;n<1000;++n){Api a;WaistHide hide;auto m=models();
  assert(hide.apply(a,m)&&a.values[0]==0&&a.values[1]==0&&hide.actor()==10);
  for(unsigned frame=0;frame<60;++frame){m[0].model.visible=m[1].model.visible=false;assert(hide.apply(a,m));}
  assert(a.writes==2); // No repeated 0 -> full -> 0 toggles while idle mounted.
  assert(hide.restore(a)&&a.values[0]==1&&a.values[1]==.65f); // Before draw event.
  m[0].waist=false;m[0].model.visible=m[1].model.visible=true;
  assert(hide.apply(a,m)&&a.values[0]==1&&a.values[1]==0); // Drawn main visible, waist sheath hidden.
  assert(hide.restore(a)&&a.values[1]==.65f); // Dismount restores native opacity.
 }
 {Api a;WaistHide hide;auto m=models();m[0].waist=false;assert(hide.apply(a,m)&&a.values[0]==1&&a.values[1]==0);}
 {Api a;WaistHide hide;auto m=models();assert(hide.apply(a,m));m[0].waist=false;
  assert(hide.apply(a,m)&&a.values[0]==1&&a.values[1]==0);}
 {Api a;WaistHide hide;auto m=models();a.values[0]=0;m[0].model.visible=false;
  assert(hide.apply(a,m));assert(hide.restore(a)&&a.values[0]==0);}
 {Api a;WaistHide hide;auto m=models();assert(hide.apply(a,m));a.values[0]=.37f;
  assert(hide.restore(a)&&a.values[0]==.37f&&hide.foreign==1);}
 {Api a;WaistHide hide;auto m=models();assert(hide.apply(a,m));a.read_fail=true;assert(!hide.restore(a));
  a.read_fail=false;assert(hide.restore(a)&&a.values[0]==1&&a.values[1]==.65f);}
 {Api a;WaistHide hide;auto m=models();assert(hide.apply(a,m));a.fail=true;assert(!hide.restore(a));
  a.fail=false;assert(hide.restore(a)&&a.values[0]==1);}
 {Api a;WaistHide hide;auto m=models();assert(hide.apply(a,m));a.live=false;auto writes=a.writes;assert(hide.restore(a)&&writes==a.writes);}
 {Api a;WaistHide hide;auto m=models();assert(hide.apply(a,m));m={};assert(hide.apply(a,m)&&a.values[0]==1&&a.values[1]==.65f);}
 {Api a;WaistHide hide;auto m=models();assert(hide.apply(a,m));
  m[0].model.component=3;m[0].model.reference=23;m[0].model.entity=33;m[0].model.scene_id=43;m[0].model.record=53;
  assert(hide.apply(a,m)&&a.values[0]==1&&a.values[2]==0&&a.values[1]==0);
  m[0].waist=false;assert(hide.apply(a,m)&&a.values[2]==.85f&&a.values[1]==0);
  assert(hide.restore(a)&&a.values[1]==.65f);}
 std::cout<<"PASS waist hiding: 1000 mount/draw/stow/dismount cycles; persistent zero, hand visible, sheath hidden, native-hidden/foreign alpha preserved, missing/dead models, restore retry\n";
}
