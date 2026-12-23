#undef NDEBUG
#include "meditation_equipment.hpp"
#include <cassert>
#include <cstdio>
namespace eq=meditation::equipment;
int main(){
 eq::Snapshot s{};
 for(unsigned i:{0u,2u}){s.models[i].record=1;s.models[i].bounds={-.12f,-.04f,-1.2f,.15f,.06f,.3f};}
 for(float h:{0.f,1.57079633f,-2.1f}){
  std::array<eq::Transform,5> t{};assert(eq::layout(s,{1500,20,-1500},h,t));
  for(unsigned i:{0u,2u}){
   const auto& b=s.models[i].bounds;const float facing=h+3.14159265358979323846f;
   auto a=eq::rotate(t[i].rotation,{(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+(b[5]-b[2])*.2f});
   a[0]+=t[i].position[0]+1000*t[i].tile[0]-1500;a[1]+=t[i].position[1]-20;a[2]+=t[i].position[2]+1000*t[i].tile[1]+1500;
   assert(std::abs(a[1])<.001f);
   assert(std::abs(a[0]*std::cos(facing)-a[2]*std::sin(facing)-(i==0?.52f:.68f))<.001f);
   assert(std::abs(a[0]*std::sin(facing)+a[2]*std::cos(facing)-(.48f+(i==0?-.5f:.5f)*.14f))<.001f);
   const auto axis=eq::rotate(t[i].rotation,{0,0,1});
   assert(axis[1]>.97f&&axis[1]<.99f); // 10/12 degrees, never vertical
   const auto guard=eq::rotate(t[i].rotation,{1,0,0});
   const float yaw=facing+(i==0?0.f:.1745329252f),len=std::hypot(guard[0],guard[2]);
   assert(std::abs(guard[0]/len-std::cos(yaw))<.00001f);
   assert(std::abs(guard[2]/len+std::sin(yaw))<.00001f);
  }
 }
 std::puts("PASS independent headings, closer spacing, 10/12deg natural lean and original 20-percent planting across headings/tiles");
}
