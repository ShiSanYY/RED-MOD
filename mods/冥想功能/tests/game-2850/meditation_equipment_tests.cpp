#include "meditation_equipment.hpp"
#include <iostream>
#include <stdexcept>
namespace eq=meditation::equipment;
void check(bool b){if(!b)throw std::runtime_error("equipment layout failed");}
std::array<float,3> world(const eq::Transform& t,std::array<float,3> p){
    p=eq::rotate(t.rotation,p);
    return {p[0]+t.position[0]+1000.f*t.tile[0],p[1]+t.position[1],p[2]+t.position[2]+1000.f*t.tile[1]};
}
int main(){
    eq::Snapshot s;
    s.models[0].record=1;s.models[0].bounds={-.062586f,-.025681f,-.921705f,.062586f,.025681f,.161128f};
    s.models[2].record=2;s.models[2].bounds={-.148542f,-.040300f,-1.281690f,.145502f,.040166f,.398219f};
    s.models[5].record=5;s.models[5].bounds={-.075998f,-.076002f,-.349069f,.075996f,.076002f,.013702f};
    s.models[6].record=6;s.models[6].bounds={-.008134f,-.060577f,-.060805f,.008116f,.060469f,.060676f};
    for(float heading:{0.f,1.57f,3.14f,-1.57f}){
        std::array<eq::Transform,7> poses{};std::array<float,3> feet={-6500.f,300.f,5500.f};
        check(eq::layout(s,feet,heading,poses));
        auto project=[&](std::array<float,3> p){const float x=p[0]-feet[0],z=p[2]-feet[2];
            return std::array<float,3>{-std::cos(heading)*x+std::sin(heading)*z,p[1]-feet[1],-std::sin(heading)*x-std::cos(heading)*z};};
        std::array<float,7> depth_lo{},depth_hi{},ground_x{},slope{},height{};
        for(unsigned i:{0u,2u,5u,6u}){
            const auto& t=poses[i];const auto& b=s.models[i].bounds;check(eq::finite(t));
            float lo=100000.f,hi=-100000.f;depth_lo[i]=100000.f;depth_hi[i]=-100000.f;
            std::array<float,3> center{};for(unsigned axis=0;axis<3;++axis)center[axis]=(b[axis]+b[axis+3])/2;
            const auto c=project(world(t,center));
            check(i<5?(c[2]>.40f&&c[2]<.56f):std::abs(c[2]-.70f)<.002f);
            check(i<5?c[0]>.4f&&c[0]<.75f:std::abs(c[0])<.002f);
            for(unsigned corner=0;corner<8;++corner){std::array<float,3> p{};
                for(unsigned axis=0;axis<3;++axis)p[axis]=b[axis+((corner>>axis)&1)*3];
                p=project(world(t,p));lo=std::fmin(lo,p[1]);hi=std::fmax(hi,p[1]);
                depth_lo[i]=std::fmin(depth_lo[i],p[2]);depth_hi[i]=std::fmax(depth_hi[i],p[2]);}
            if(i<5){
                auto tip=center,top=center;tip[2]=b[2];top[2]=b[5];
                const auto a=project(world(t,tip)),z=project(world(t,top));
                check(a[1]<-.15f&&z[1]>.8f);
                // Measure the submerged fraction along the actual blade axis.
                check(std::abs(-a[1]/(z[1]-a[1])-.2f)<.001f);
                slope[i]=(z[0]-a[0])/(z[1]-a[1]);ground_x[i]=a[0]-a[1]*slope[i];height[i]=z[1];
            }else{
                const auto up=eq::rotate(t.rotation,{0,0,1});check(up[1]>.999f);
                if(i==5)check(lo<-.009f&&lo>-.015f&&hi>.30f);
                else check(hi<-.004f&&hi>-.007f);
            }
        }
        // Near-upright axes cross above ground and below both hilts.
        check(slope[0]>.15f&&slope[0]<.3f&&slope[2]<-.1f&&slope[2]>-.3f);
        const float crossing=(ground_x[2]-ground_x[0])/(slope[0]-slope[2]);
        check(crossing>.5f&&crossing<height[0]&&crossing<height[2]);
        // A separating plane exists even for the full bounds: no overlap.
        const float gap=depth_lo[2]-depth_hi[0];check(gap>.002f&&gap<.006f);
    }
    std::array<eq::Transform,7> out{};check(!eq::layout(s,{NAN,0,0},0,out));check(!eq::layout(s,{0,0,0},NAN,out));
    check(eq::active_pose(0x377b9c4d,0x377b9c4d));
    check(eq::active_pose(0x377b9c4d,0x5423917c));check(eq::active_pose(0x5423917c,0x377b9c4d));
    check(eq::active_pose(0x5423917c,0x5423917c));
    check(!eq::active_pose(0,0x377b9c4d));check(!eq::active_pose(0x5423917c,0xdeadbeef));
    // The observed V2 15 ms installation gap must retain the original snapshot.
    check(eq::keep_handoff(true,true,1382375,1382359));check(eq::keep_handoff(true,true,1150,1000));
    check(!eq::keep_handoff(true,true,1151,1000));check(!eq::keep_handoff(true,true,999,1000));
    check(!eq::keep_handoff(false,true,1001,1000));check(!eq::keep_handoff(true,false,1001,1000));
    check(!eq::keep_handoff(true,true,10,0));
    eq::Model socket_model;socket_model.sockets={10,11};check(eq::socket_compatible(socket_model,{20,21}));
    socket_model.original.position[0]=1;check(!eq::socket_compatible(socket_model,{20,21}));
    check(eq::socket_compatible(socket_model,{10,11}));
    std::cout<<"PASS actual bounds, one-fifth insertion, leaning cross with separated depth bounds, centred upright lantern, submerged ring, four headings, tiled coordinates, bounded transition and invalid input refusal\n";
}
