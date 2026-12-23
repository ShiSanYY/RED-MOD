#ifdef NDEBUG
#undef NDEBUG
#endif
#include "meditation_equipment.hpp"
#define meditation previous_meditation
#include "../../src/release-1.3.4/meditation_equipment.hpp"
#undef meditation
#include <cassert>
#include <cstdio>
namespace eq=meditation::equipment;
namespace old=previous_meditation::equipment;
int main(){
    eq::Snapshot s{};old::Snapshot before{};
    for(unsigned i:{0u,2u}){
        s.models[i].record=before.models[i].record=1;
        s.models[i].bounds=before.models[i].bounds={-.12f,-.04f,-.3f,.15f,.06f,1.4f};
    }
    for(float heading:{0.f,1.57079633f,-2.1f}){
        std::array<eq::Transform,5> next{};std::array<old::Transform,5> prior{};
        assert(eq::layout(s,{1500.f,20.f,-1500.f},heading,next));
        assert(old::layout(before,{1500.f,20.f,-1500.f},heading,prior));
        for(unsigned i:{0u,2u}){
            const auto& b=s.models[i].bounds;
            const std::array<float,3> anchor{(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+(b[5]-b[2])*.2f};
            auto p=eq::rotate(next[i].rotation,anchor),q=old::rotate(prior[i].rotation,anchor);
            for(unsigned axis=0;axis<3;++axis){
                p[axis]+=next[i].position[axis]+(axis==1?0:1000.f*next[i].tile[axis==0?0:1]);
                q[axis]+=prior[i].position[axis]+(axis==1?0:1000.f*prior[i].tile[axis==0?0:1]);
                assert(std::abs(p[axis]-q[axis])<.001f);
            }
            auto v=old::rotate(prior[i].rotation,{1,0,0});
            auto w=eq::rotate(next[i].rotation,{1,0,0});
            constexpr float c=.70710678f;
            assert(std::abs(w[0]-(c*v[0]-c*v[2]))<.00001f);
            assert(std::abs(w[1]-v[1])<.00001f);
            assert(std::abs(w[2]-(c*v[0]+c*v[2]))<.00001f);
        }
    }
    std::puts("PASS: both weapons clockwise 45 degrees; planted world anchors unchanged across headings and tiles");
}
