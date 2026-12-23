#undef NDEBUG
#include "meditation_equipment.hpp"
#define meditation previous_meditation
#include "../../src/boundary-vtable-1.7.8/meditation_equipment.hpp"
#undef meditation
#define meditation baseline_meditation
#include "../../src/f11-spacing-1.7.12/meditation_equipment.hpp"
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
int main(){
 eq::Snapshot s{};s.models[0].record=1;s.models[2].record=2;
 s.models[0].bounds={-.062586f,-.025681f,-.921705f,.062586f,.025681f,.161128f};
 s.models[2].bounds={-.148542f,-.040300f,-1.281690f,.145502f,.040166f,.398219f};
 previous_meditation::equipment::Snapshot prior{};
 for(unsigned i:{0u,2u}){prior.models[i].record=s.models[i].record;prior.models[i].bounds=s.models[i].bounds;}
 for(float h:{0.f,1.57079633f,-2.1f,3.14159265f})for(float origin:{0.f,499.95f,-500.05f,1500.f}){
  const V feet={origin,20,-origin};std::array<eq::Transform,5> t{};assert(eq::layout(s,feet,h,t));
  std::array<previous_meditation::equipment::Transform,5> old{};
  assert(previous_meditation::equipment::layout(prior,feet,h,old));
  std::array<V,2> anchors{},ground{};float real_height=0,preview_height=0;
  for(unsigned j=0;j<2;++j){const auto& b=s.models[j*2].bounds;const float length=b[5]-b[2];
   const V local={(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+length*.2f};
   anchors[j]=world(t[j*2],local);assert(std::abs(anchors[j][1]-feet[1])<.0003f);
   const auto axis=preview({0,1,0},j);
   ground[j]={(j==0?-.165f:.035f)+axis[0]*.12f/axis[1],0,(j==0?-.04f:.06f)+axis[2]*.12f/axis[1]};
   real_height+=length*.8f*axis[1];preview_height+=1.25f*axis[1]-.12f;
   for(unsigned a=0;a<3;++a){V mesh{};mesh[a]=1;const auto expected=frame(preview({-mesh[0],mesh[2],mesh[1]},j),h);
    const auto actual=eq::rotate(t[j*2].rotation,mesh);
    for(unsigned k=0;k<3;++k)assert(std::abs(actual[k]-expected[k])<.00001f);}
   if(j==1){auto p=previous_meditation::equipment::rotate(old[2].rotation,local);
    for(unsigned k=0;k<3;++k){p[k]+=old[2].position[k]+(k==1?0:1000.f*old[2].tile[k==0?0:1]);
     assert(std::abs(p[k]-anchors[j][k])<.0003f);}}
  }
  auto local_delta=minus(ground[0],ground[1]);local_delta[2]=-local_delta[2];local_delta[0]*=(1.f/18.f);auto delta=frame(local_delta,h);const float scale=real_height/preview_height;
  V correction=minus(anchors[0],anchors[1]);for(unsigned k=0;k<3;++k)correction[k]-=delta[k]*scale;
  assert(std::abs(dot(correction,frame({1,0,0},h)))<.0003f); // exact selected front projection
  assert(std::abs(correction[1])<.0003f);
  const float depth_correction=dot(correction,frame({0,0,1},h));
  assert(depth_correction>=-.0003f&&depth_correction<=.3f);
  assert(dot(minus(anchors[0],anchors[1]),frame({0,0,1},h))>.05f);
  assert(std::hypot(anchors[0][0]-feet[0],anchors[0][2]-feet[2])<std::hypot(anchors[1][0]-feet[0],anchors[1][2]-feet[2]));
  baseline_meditation::equipment::Snapshot baseline{};
  for(unsigned i:{0u,2u}){baseline.models[i].record=s.models[i].record;baseline.models[i].bounds=s.models[i].bounds;}
  std::array<baseline_meditation::equipment::Transform,5> previous{};
  assert(baseline_meditation::equipment::layout(baseline,feet,h,previous));
  std::array<V,2> old_anchors{};
  for(unsigned j=0;j<2;++j){const auto& b=s.models[j*2].bounds;
   auto p=baseline_meditation::equipment::rotate(previous[j*2].rotation,{(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+(b[5]-b[2])*.2f});
   for(unsigned k=0;k<3;++k)old_anchors[j][k]=p[k]+previous[j*2].position[k]+(k==1?0:1000.f*previous[j*2].tile[k==0?0:1]);}
  const auto before=minus(old_anchors[0],old_anchors[1]),after=minus(anchors[0],anchors[1]);
  assert(std::abs(dot(after,frame({1,0,0},h))-dot(before,frame({1,0,0},h))/3.f)<.0004f);
  assert(std::hypot(after[0],after[2])<std::hypot(before[0],before[2]));
  const float gap=clearance(s,t);std::fprintf(stderr,"h %.3f origin %.2f visible-scale %.5f OBB-clearance %.5fm\n",h,origin,scale,gap);
  assert(gap>.009f);
  if(h==0&&origin==0)std::fprintf(stderr,"model-clearance depth adjustment %.5fm\n",depth_correction);
  eq::Transform identity{};for(unsigned i:{1u,3u,4u})assert(std::memcmp(&t[i],&identity,sizeof(identity))==0);
 }
 std::array<eq::Transform,5> result{};auto bad=s;bad.models[0].record=0;assert(!eq::layout(bad,{0,0,0},0,result));
 bad=s;bad.models[2].bounds[2]=NAN;assert(!eq::layout(bad,{0,0,0},0,result));
 assert(!eq::layout(s,{NAN,0,0},0,result));assert(!eq::layout(s,{0,0,0},NAN,result));
 std::puts("PASS independent preview Euler axes, signed frame mapping, real visible-height scaling, secondary anchor, insertion, all corners separation, tile boundaries, untouched other models, invalid rejection");
}
