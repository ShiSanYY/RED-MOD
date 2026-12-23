#include "sheathed_layout.hpp"
#include <iostream>
#include <stdexcept>
namespace eq=meditation::equipment;
void check(bool b){if(!b)throw std::runtime_error("F10 layout contract");}
std::array<float,3> point(const eq::Transform& t,std::array<float,3> p){
    p=eq::rotate(t.rotation,p);
    return {p[0]+t.position[0]+1000*t.tile[0],p[1]+t.position[1],p[2]+t.position[2]+1000*t.tile[1]};
}
int main(){
    eq::Snapshot s{};
    // Actual captured mesh bounds; origin is at the hilt, tip towards -Z.
    s.models[0].bounds={-.062586f,-.025681f,-.921705f,.062586f,.025681f,.161128f};
    s.models[1].bounds={-.057792f,-.031480f,-.925515f,.053555f,.048935f,0.f};
    s.models[2].bounds={-.148542f,-.040300f,-1.281690f,.145502f,.040166f,.398219f};
    s.models[3].bounds={-.050360f,-.028169f,-1.281710f,.053942f,.028169f,0.f};
    for(unsigned i=0;i<4;++i)s.models[i].record=i+1;
    for(float h:{0.f,1.5707963268f,3.1415926536f,-1.5707963268f,.8f})
    for(float x:{0.f,499.9f,-500.1f,6500.f}){
        std::array<float,3> feet={x,200.f,-6500.f};std::array<eq::Transform,5> t{};
        check(eq::sheathed_layout(s,feet,h,t));
        std::array<float,3> group{};
        for(unsigned pair=0;pair<2;++pair){
            const unsigned i=pair*2;check(eq::same_world_pose(t[i],t[i+1]));
            auto axis=eq::rotate(t[i].rotation,{0,0,-1});
            const float fx=-std::sin(h),fz=-std::cos(h),rx=std::cos(h),rz=-std::sin(h);
            check(std::abs(axis[0]*fx+axis[2]*fz-.965925826f)<.00001f);
            check(std::abs(axis[0]*rx+axis[2]*rz+.258819045f)<.00001f); // toward LEFT = CCW
            check(std::abs(axis[1])<.00001f);
            float low=1e6f;std::array<float,6> b{};
            for(unsigned a=0;a<3;++a){b[a]=std::fmin(s.models[i].bounds[a],s.models[i+1].bounds[a]);
                b[a+3]=std::fmax(s.models[i].bounds[a+3],s.models[i+1].bounds[a+3]);}
            const auto c=point(t[i],{(b[0]+b[3])/2,(b[1]+b[4])/2,(b[2]+b[5])/2});
            for(unsigned a=0;a<3;++a)group[a]+=c[a]/2;
            for(unsigned corner=0;corner<8;++corner){auto p=point(t[i],{b[(corner&1)?3:0],b[(corner&2)?4:1],b[(corner&4)?5:2]});low=std::fmin(low,p[1]);}
            check(std::abs(low-feet[1]-.005f)<.0001f);
        }
        check(std::abs(group[0]-feet[0]-std::cos(h))<.001f);
        check(std::abs(group[2]-feet[2]+std::sin(h))<.001f);
    }
    std::array<eq::Transform,5> t{};
    auto bad=s;bad.models[1].record=0;check(!eq::sheathed_layout(bad,{0,0,0},0,t));
    bad=s;bad.models[2]={};bad.models[3]={};check(eq::sheathed_layout(bad,{0,0,0},0,t));
    bad=s;bad.models[0].original.position[0]=.1f;check(!eq::sheathed_layout(bad,{0,0,0},0,t));
    check(!eq::sheathed_layout(s,{NAN,0,0},0,t));check(!eq::sheathed_layout(s,{0,0,0},NAN,t));
    std::cout<<"PASS paired origin, right 1m, CCW 15deg, flat floor, tile boundaries, single pair, unsupported offsets\n";
}
