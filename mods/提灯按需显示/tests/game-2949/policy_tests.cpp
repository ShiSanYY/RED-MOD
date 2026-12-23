#include "lantern_memory.hpp"
#undef NDEBUG
#include <cassert>
#include <iostream>
struct Mesh {float opacity=1.f;unsigned generation=1;};
struct Api {
    float alpha=1.f;unsigned generation=1,writes{};bool fail{};
    bool owns(const Mesh& m){return generation==m.generation;}
    bool value(const Mesh&,float& out){out=alpha;return true;}
    bool opacity(const Mesh&,float a){if(fail){fail=false;return false;}alpha=a;++writes;return true;}
};
int main() {
    using namespace lantern;
    assert(pose("LHand_Lantern_Socket","Hand_L_ChildSocket")==Pose::raised);
    assert(pose("Physics_ThighR_00_Socket","Pelvis_R_ChildSocket")==Pose::stowed);
    assert(pose("LHand_Lantern_Socket","Pelvis_R_ChildSocket")==Pose::unknown);
    assert(pose("Spine2_B_Shield_Socket","Hand_L_ChildSocket")==Pose::unknown);
    Api api;Lease<Mesh> l;
    for(unsigned i=0;i<10000;++i){assert(l.hide(api,{1.f,1}));assert(api.alpha==0);assert(l.restore(api));assert(api.alpha==1);}
    assert(l.hide(api,{1.f,1}));api.alpha=.4f;auto count=api.writes;assert(l.restore(api));assert(api.alpha==.4f&&api.writes==count);
    api.alpha=.6f;assert(l.hide(api,{.6f,1}));assert(l.restore(api)&&api.alpha==.6f);
    assert(l.hide(api,{.6f,1}));api.generation=2;count=api.writes;assert(l.restore(api));assert(api.writes==count);
    assert(!l.hide(api,{1.f,1}));assert(!l.hide(api,{NAN,2}));assert(!l.hide(api,{0.f,2}));
    api.alpha=1;api.fail=true;assert(!l.hide(api,{1.f,2}));assert(!l.active&&api.alpha==1);
    std::cout<<"PASS pose discrimination; 10000 hide/restore cycles; native alpha precedence; replaced object; failure rollback\n";
}
