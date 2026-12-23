#include "transition_ease.hpp"
#include <iostream>
#undef NDEBUG
#include <cassert>
using namespace mounted;
struct Api {
 BlendState b{10,{20,21},{30,31},{40,41},30,2,.35f,0,0,true};
 bool live=true,fail=false;unsigned writes{};
 bool alive(const Model&){return live;}
 bool blend(const Model&,BlendState& out){out=b;return live;}
 bool curve(const Model&,const BlendState& e,unsigned char target){
  if(fail||!live||e.curve!=b.curve)return false;b.curve=target;++writes;return true;
 }
};
int main(){
 Model m{};m.actor=123;
 for(unsigned fps:{30,60,144}){
  Api a;TransitionEase ease;assert(ease.apply(a,m)&&a.b.curve==8&&ease.starts==1);
  for(unsigned i=1;i<fps;++i){a.b.progress=std::min(1.f,i/(fps*.35f));a.b.weight=a.b.progress;
   if(a.b.progress==1)a.b.state=0;
   assert(ease.apply(a,m));
  }
  assert(a.b.curve==30&&a.writes==2&&ease.completed==1);
 }
 for(unsigned mode=0;mode<5;++mode){Api a;TransitionEase e;
  if(mode==0)a.b.relevant=false;if(mode==1)a.b.curve=5;if(mode==2)a.b.progress=.02f;
  if(mode==3)a.b.weight=.2f;if(mode==4)a.b.duration=1;
  assert(e.apply(a,m)&&a.writes==0);
 }
 {Api a;TransitionEase e;assert(e.apply(a,m));a.b.curve=4;assert(e.clear(a)&&a.b.curve==4);}
 {Api a;TransitionEase e;assert(e.apply(a,m));a.b.requests[0]++;a.b.curve=30;assert(e.apply(a,m)&&a.b.curve==30&&e.abandoned==1);}
 {Api a;TransitionEase e;assert(e.apply(a,m));assert(e.clear(a)&&a.b.curve==30);}
 {Api a;TransitionEase e;assert(e.apply(a,m));a.fail=true;assert(!e.clear(a));a.fail=false;assert(e.clear(a)&&a.b.curve==30);}
 {Api a;TransitionEase e;assert(e.apply(a,m));a.live=false;assert(e.clear(a)&&a.writes==1);}
 {Api a;TransitionEase e;a.fail=true;assert(!e.apply(a,m));a.b.curve=8;a.fail=false;
  assert(e.clear(a)&&a.b.curve==30);}
 std::cout<<"PASS easing lease: native timing, zero-weight start, 30/60/144 FPS, finish/dismount, interruption, foreign curve, failed restore retry, dead holder\n";
}
