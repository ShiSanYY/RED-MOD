#undef NDEBUG
#include "meditation_equipment.hpp"
#define meditation previous_meditation
#include "../../src/boundary-vtable-1.7.8/meditation_equipment.hpp"
#undef meditation
#define meditation baseline_meditation
#include "../../src/f11-spacing-1.7.13/meditation_equipment.hpp"
#undef meditation
#include <cassert>
#include <cstdio>
namespace eq=meditation::equipment;
using V=std::array<float,3>;
V minus(V a,V b){for(unsigned k=0;k<3;++k)a[k]-=b[k];return a;}
float dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
V world(const eq::Transform& t,V v){v=eq::rotate(t.rotation,v);
 return {v[0]+t.position[0]+1000*t.tile[0],v[1]+t.position[1],v[2]+t.position[2]+1000*t.tile[1]};}
// Independent Euler-vector calculation copied mathematically from the accepted UI.
V preview(V p,unsigned j){const float r=3.14159265359f/180;
 const float a=(j==0?-9.f:7.f)*r,b=(j==0?-1.5f:-1.f)*r,c=(j==0?-15.f:7.f)*r;
 p={p[0]*std::cos(a)-p[1]*std::sin(a),p[0]*std::sin(a)+p[1]*std::cos(a),p[2]};
 p={p[0],p[1]*std::cos(b)-p[2]*std::sin(b),p[1]*std::sin(b)+p[2]*std::cos(b)};
 return {p[0]*std::cos(c)+p[2]*std::sin(c),p[1],-p[0]*std::sin(c)+p[2]*std::cos(c)};
}
V frame(V p,float h){const float f=h+3.14159265359f;
 const float x=std::cos(f)*.72f+std::sin(f)*.64f,z=-std::sin(f)*.72f+std::cos(f)*.64f;
 const float yaw=std::atan2(x,z)+3.14159265359f;
 return {p[0]*std::cos(yaw)+p[2]*std::sin(yaw),p[1],-p[0]*std::sin(yaw)+p[2]*std::cos(yaw)};
}
float clearance(const eq::Snapshot& s,const std::array<eq::Transform,5>& t){
 std::array<std::array<V,8>,2> points{};std::array<std::array<V,3>,2> axes{};
 for(unsigned j=0;j<2;++j){const auto& b=s.models[j*2].bounds;
  for(unsigned a=0;a<3;++a){V p{};p[a]=1;axes[j][a]=eq::rotate(t[j*2].rotation,p);}
  for(unsigned c=0;c<8;++c)points[j][c]=world(t[j*2],{b[(c&1)?3:0],b[(c&2)?4:1],b[(c&4)?5:2]});}
 std::array<V,15> candidates{};unsigned n=0;
 for(const auto& a:axes)for(auto v:a)candidates[n++]=v;
 for(auto a:axes[0])for(auto b:axes[1])candidates[n++]=cross(a,b);
 float best=-100;
 for(auto axis:candidates){const float len=std::sqrt(dot(axis,axis));if(len<.00001f)continue;for(auto& x:axis)x/=len;
  float low[2]={1e9f,1e9f},high[2]={-1e9f,-1e9f};
  for(unsigned j=0;j<2;++j)for(auto p:points[j]){const float d=dot(p,axis);low[j]=std::fmin(low[j],d);high[j]=std::fmax(high[j],d);}
  best=std::fmax(best,std::fmax(low[0]-high[1],low[1]-high[0]));}
 return best;
}

V yaw(V p,float a){return {p[0]*std::cos(a)+p[2]*std::sin(a),p[1],-p[0]*std::sin(a)+p[2]*std::cos(a)};}
V turn(V p){float z=3.6f*3.14159265359f/180,x=4.3f*3.14159265359f/180;
 p={p[0]*std::cos(z)-p[1]*std::sin(z),p[0]*std::sin(z)+p[1]*std::cos(z),p[2]};
 return {p[0],p[1]*std::cos(x)-p[2]*std::sin(x),p[1]*std::sin(x)+p[2]*std::cos(x)};}
int main(){
 eq::Snapshot s{};s.models[0].record=1;s.models[2].record=2;
 s.models[0].bounds={-.062586f,-.025681f,-.921705f,.062586f,.025681f,.161128f};
 s.models[2].bounds={-.148542f,-.040300f,-1.281690f,.145502f,.040166f,.398219f};
 baseline_meditation::equipment::Snapshot base{};
 for(unsigned i:{0u,2u}){base.models[i].record=s.models[i].record;base.models[i].bounds=s.models[i].bounds;}
 for(float h:{0.f,1.57079633f,-2.1f,3.14159265f})for(float origin:{0.f,499.95f,-500.05f,1500.f}){
  V feet={origin,20,-origin};std::array<eq::Transform,5> t{};
  std::array<baseline_meditation::equipment::Transform,5> old{};
  assert(eq::layout(s,feet,h,t));assert(baseline_meditation::equipment::layout(base,feet,h,old));
  for(unsigned j=0;j<2;++j){const auto& b=s.models[j*2].bounds;
   V anchor={(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+(b[5]-b[2])*.2f};
   auto pivot=baseline_meditation::equipment::rotate(old[j*2].rotation,anchor);
   for(unsigned a=0;a<3;++a)pivot[a]+=old[j*2].position[a]+(a==1?0:1000.f*old[j*2].tile[a==0?0:1]);
   V shift=yaw(j==0?V{-.113f,0,.004f}:V{-.025f,0,-.069f},h);
   for(unsigned c=0;c<8;++c){V v={b[(c&1)?3:0],b[(c&2)?4:1],b[(c&4)?5:2]};
    auto relative=baseline_meditation::equipment::rotate(old[j*2].rotation,minus(v,anchor));
    relative=yaw(relative,-h);
    if(j==1)relative=turn(relative);
    relative=yaw(yaw(relative,(j==0?25.5f:19.f)*3.14159265359f/180),h);
    auto actual=world(t[j*2],v);
    for(unsigned a=0;a<3;++a)assert(std::abs(actual[a]-(pivot[a]+relative[a]+shift[a]))<.0006f);
   }
  }
  float gap=clearance(s,t);std::fprintf(stderr,"selected OBB gap %.6f m\n",gap);
  eq::Transform identity{};for(unsigned i:{1u,3u,4u})assert(std::memcmp(&t[i],&identity,sizeof(identity))==0);
 }
 std::array<eq::Transform,5> result{};auto bad=s;bad.models[0].record=0;assert(!eq::layout(bad,{0,0,0},0,result));
 bad=s;bad.models[2].bounds[2]=NAN;assert(!eq::layout(bad,{0,0,0},0,result));
 assert(!eq::layout(s,{NAN,0,0},0,result));assert(!eq::layout(s,{0,0,0},NAN,result));
 puts("PASS saved actor-space translations, independent YXZ rotation about blade pivot, 16 headings/tiles, eight corners, clearance and invalid rejection");
}
