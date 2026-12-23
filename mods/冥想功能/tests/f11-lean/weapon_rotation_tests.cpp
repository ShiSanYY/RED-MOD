#undef NDEBUG
#include "meditation_equipment.hpp"
#define meditation previous_meditation
#include "../../src/f11-faces-1.7.5/meditation_equipment.hpp"
#undef meditation
#include <cassert>
#include <cstdio>
namespace eq=meditation::equipment;
std::array<float,3> world(const eq::Transform& t,std::array<float,3> v){v=eq::rotate(t.rotation,v);
 return {v[0]+t.position[0]+1000*t.tile[0],v[1]+t.position[1],v[2]+t.position[2]+1000*t.tile[1]};}
int main(){
 eq::Snapshot s{};s.models[0].record=1;s.models[2].record=2;
 s.models[0].bounds={-.062586f,-.025681f,-.921705f,.062586f,.025681f,.161128f};
 s.models[2].bounds={-.148542f,-.040300f,-1.281690f,.145502f,.040166f,.398219f};
 previous_meditation::equipment::Snapshot prior{};
 for(unsigned i:{0u,2u}){prior.models[i].record=s.models[i].record;prior.models[i].bounds=s.models[i].bounds;}
 for(float h:{0.f,1.57079633f,-2.1f}){
  std::array<eq::Transform,5> t{};assert(eq::layout(s,{1500,20,-1500},h,t));
  std::array<previous_meditation::equipment::Transform,5> old{};
  assert(previous_meditation::equipment::layout(prior,{1500,20,-1500},h,old));
  std::array<std::array<float,3>,2> anchor{};
  for(unsigned j=0;j<2;++j){const unsigned i=j*2;const auto& b=s.models[i].bounds;
   anchor[j]=world(t[i],{(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+(b[5]-b[2])*.2f});
   assert(std::abs(anchor[j][1]-20)<.001f);
   auto n=eq::rotate(t[i].rotation,{0,1,0}); // broad face, NOT cutting edge/long axis
   float dx=1500-anchor[j][0],dz=-1500-anchor[j][2],len=std::hypot(dx,dz);
   assert((n[0]*dx+n[2]*dz)/len>std::cos(.2617993878f)); // within 15deg of actual actor
   const auto blade=eq::rotate(t[i].rotation,{0,0,1});assert(std::abs(blade[1]-std::cos(j==0?.0698131701f:.1221730476f))<.00001f);
   const auto old_normal=previous_meditation::equipment::rotate(old[i].rotation,{0,1,0});
   for(unsigned a=0;a<3;++a)assert(std::abs(old_normal[a]-n[a])<.00001f);
   auto old_anchor=previous_meditation::equipment::rotate(old[i].rotation,{(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+(b[5]-b[2])*.2f});
   for(unsigned a=0;a<3;++a){old_anchor[a]+=old[i].position[a]+(a==1?0:1000.f*old[i].tile[a==0?0:1]);
       assert(std::abs(old_anchor[a]-anchor[j][a])<.001f);}
   const auto edge=eq::rotate(t[i].rotation,{1,0,0});
   assert((blade[0]*edge[0]+blade[2]*edge[2])*(j==0?1.f:-1.f)>0);
  }
  const float f=h+3.14159265359f;
  assert(std::abs((anchor[0][0]+anchor[1][0])/2-1500-(std::cos(f)*.72f+std::sin(f)*.64f))<.001f);
  assert(std::abs((anchor[0][2]+anchor[1][2])/2+1500-(-std::sin(f)*.72f+std::cos(f)*.64f))<.001f);
  float dx=anchor[1][0]-anchor[0][0],dz=anchor[1][2]-anchor[0][2],gap=std::hypot(dx,dz);
  const float olddepth=(.051362f+.080466f)/2+.04f;
  assert(gap<std::hypot(.16f,olddepth));dx/=gap;dz/=gap;
  float high=-1e9f,low=1e9f;
  for(unsigned j=0;j<2;++j)for(unsigned c=0;c<8;++c){const auto& b=s.models[j*2].bounds;
   const auto p=world(t[j*2],{b[(c&1)?3:0],b[(c&2)?4:1],b[(c&4)?5:2]});
   const float dot=(p[0]-1500)*dx+(p[2]+1500)*dz;
   if(j==0)high=std::fmax(high,dot);else low=std::fmin(low,dot);}
  assert(low-high>.009f); // independent projection of all 16 corners proves non-overlap
  std::printf("gap %.4fm, separating clearance %.4fm\n",gap,low-high);
 }
 std::puts("PASS broad faces within 15deg, asymmetric yaw, fixed group center, closer spacing, complete mesh-box separation, 4/7deg opposite lean, identical 1.7.5 anchors and broad-face normals");
}
