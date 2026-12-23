#include "sheathed_layout.hpp"
#include <iostream>
#include <stdexcept>
namespace eq=meditation::equipment;
void check(bool b){if(!b)throw std::runtime_error("reference layout contract");}
std::array<float,3> point(const eq::Transform& t,std::array<float,3> p){
    p=eq::rotate(t.rotation,p);return {p[0]+t.position[0]+1000*t.tile[0],p[1]+t.position[1],p[2]+t.position[2]+1000*t.tile[1]};
}
int main(){
    eq::Snapshot s{};for(unsigned i=0;i<4;++i){s.models[i].record=i+1;s.models[i].bounds={-.15f,-.04f,-1.28f,.15f,.04f,.4f};}
    for(float h:{0.f,1.5707963268f,3.1415926536f,-1.5707963268f,.8f})
    for(float x:{0.f,499.9f,-500.1f,6500.f}){
        std::array<float,3> feet={x,200.f,-6500.f};std::array<eq::Transform,5> t{};
        check(eq::sheathed_layout(s,feet,h,t));check(eq::same_world_pose(t[2],t[3]));
        const auto c=point(t[2],{0,0,-.44f});
        // Opposite side to 1.7.0 and 25% closer, as specified by screenshot.
        check(std::abs(c[0]-feet[0]+.75f*std::cos(h))<.001f);
        check(std::abs(c[2]-feet[2]-.75f*std::sin(h))<.001f);
        const auto hilt=eq::rotate(t[2].rotation,{0,0,1});
        check(std::abs(hilt[1])<.00001f);
        check(std::abs(hilt[0]*(-std::sin(h))+hilt[2]*(-std::cos(h))-.965925826f)<.00001f);
        check(std::abs(hilt[0]*std::cos(h)-hilt[2]*std::sin(h)-.258819045f)<.00001f);
        const auto bottom=point(t[2],{0,-.04f,0});check(std::abs(bottom[1]-feet[1]-.005f)<.0001f);
        eq::Transform identity{};check(std::memcmp(&t[0],&identity,44)==0&&std::memcmp(&t[1],&identity,44)==0);
    }
    std::array<eq::Transform,5> t{};
    auto bad=s;bad.models[3].record=0;check(!eq::sheathed_layout(bad,{0,0,0},0,t));
    bad=s;bad.models[0]={};bad.models[1]={};check(eq::sheathed_layout(bad,{0,0,0},0,t));
    bad=s;bad.models[2]={};bad.models[3]={};check(eq::sheathed_layout(bad,{0,0,0},0,t));
    bad=s;bad.models[2].original.position[0]=.1f;check(!eq::sheathed_layout(bad,{0,0,0},0,t));
    bad={};check(!eq::sheathed_layout(bad,{0,0,0},0,t));
    check(!eq::sheathed_layout(s,{NAN,0,0},0,t));check(!eq::sheathed_layout(s,{0,0,0},NAN,t));
    std::cout<<"PASS reference side and tilt, hilt forward, 0.75m, two-hand pair, hidden-only one-hand targets, tile boundaries\n";
}
