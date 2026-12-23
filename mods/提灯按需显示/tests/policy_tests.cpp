#include "lantern_memory.hpp"
#include "action_policy.hpp"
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
struct Def {unsigned index{};};
struct Actions {
    std::array<std::array<std::uint8_t,152>,4> bytes{};
    unsigned writes{},fail_at=999;bool alive=true;
    Actions(){for(unsigned i=0;i<4;++i)std::memcpy(bytes[i].data(),lantern::action_guards[i+1].bytes,152);}
    bool owns(Def){return alive;}
    bool read(Def d,std::array<std::uint8_t,152>& b){b=bytes[d.index];return true;}
    bool write(Def d,const std::uint8_t* p){if(writes++==fail_at)return false;std::memcpy(bytes[d.index].data()+0x90,p,4);return true;}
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
    std::array<Def,4> defs={Def{0},Def{1},Def{2},Def{3}};
    Actions a;const auto original=a.bytes;ActionLease<Def> action;
    assert(action.apply(a,defs));
    for(unsigned i=0;i<4;++i)for(unsigned j=0;j<152;++j)assert(a.bytes[i][j]==(j>=0x90&&j<0x94?0:original[i][j]));
    assert(action.restore(a)&&a.bytes==original);
    a.fail_at=a.writes+2;assert(!action.apply(a,defs));assert(a.bytes==original&&!action.active());
    a.fail_at=999;a.bytes[1][0x80]^=1;count=a.writes;assert(!action.apply(a,defs));assert(a.writes==count);
    a.bytes=original;assert(action.apply(a,defs));a.alive=false;count=a.writes;assert(action.restore(a));assert(a.writes==count);
    std::cout<<"PASS pose discrimination; 10000 hide/restore cycles; native alpha precedence; replaced object; failure rollback; exact four action-reference edits; source drift rejection\n";
}
