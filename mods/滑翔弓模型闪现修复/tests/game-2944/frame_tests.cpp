#include <windows.h>
#include "safetyhook.hpp"
#include <array>
#include <algorithm>
#undef NDEBUG
#include <cassert>
#include <cstring>
#include <iostream>
extern "C" {
 std::uintptr_t fixture_frame(void*);
 extern unsigned char fixture_bow_pre[],fixture_bow_post[],fixture_lantern_pre[],fixture_lantern_post[],fixture_return[];
}
unsigned phase{},calls{};std::array<std::uintptr_t,16> frame{};std::array<float,32> data{};
void bp(safetyhook::Context&){assert(phase==0);phase=1;}
void lp(safetyhook::Context&){assert(phase==1);phase=2;}
void idle(safetyhook::Context&){assert(phase==3);phase=4;}
void la(safetyhook::Context&){assert(phase==4);phase=5;}
void ba(safetyhook::Context&){assert(phase==5);phase=6;}
extern "C" void fixture_native(void* self,std::uintptr_t second,std::uintptr_t third){assert(phase==2&&self==frame.data()&&second==frame[12]&&third==frame[3]);assert(__builtin_return_address(0)==fixture_return);phase=3;++calls;}
int main(){
 constexpr unsigned char pre[]={0x49,0x8b,0x45,0x60,0xc5,0xfa,0x10,0x48,0x64},post[]={0x48,0x8d,0x55,0xc7,0x4c,0x8b,0x7d,0x7f};
 assert(!std::memcmp(fixture_bow_pre,pre,9)&&!std::memcmp(fixture_bow_post,post,8));
 std::array<int,3> order={0,1,2};unsigned permutations=0;
 do{
  std::array<safetyhook::MidHook,5> h;
  for(int group:order){
   auto make=[&](int i,void* at,auto cb,unsigned bytes){auto v=safetyhook::MidHook::create(at,cb,safetyhook::MidHook::StartDisabled);assert(v&&v->original_bytes().size()==bytes);h[i]=std::move(*v);assert(h[i].enable());};
   if(group==0){make(0,fixture_bow_pre,bp,9);make(1,fixture_bow_post,ba,8);}
   if(group==1){make(2,fixture_lantern_pre,lp,8);make(3,fixture_lantern_post,la,6);}
   if(group==2)make(4,fixture_return,idle,8);
  }
  for(unsigned i=0;i<10000;++i){frame[12]=std::uintptr_t(data.data());frame[3]=123+i;frame[5]=456+i;frame[14]=i%2;phase=0;assert(fixture_frame(frame.data())==frame[14]&&phase==6);}
  ++permutations;
 }while(std::next_permutation(order.begin(),order.end()));
 assert(calls==60000&&permutations==6);
 std::cout<<"PASS 60000 frames; all six bow/lantern/idle installation orders; 2944 exact 9/8-byte bow sites; original caller, registers and both branches\n";
}
