#include "bow_memory.hpp"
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
int main(){
 using namespace backbow;
 assert(on_back("Spine2_B_RangeWeapon_Socket","Spine2_B_RangeWeapon_ChildSocket"));
 assert(!on_back("LHand_Bow_Socket","Spine2_B_RangeWeapon_ChildSocket"));
 assert(!on_back("Spine2_B_Shield_Socket","Spine2_B_RangeWeapon_ChildSocket"));
 assert(!on_back("Spine2_B_RangeWeapon_Socket","unknown"));
 Api a;Lease<Mesh> l;
 for(unsigned i=0;i<10000;++i){assert(l.hide(a,{1.f,1}));assert(a.alpha==0);assert(l.restore(a)&&a.alpha==1);}
 assert(l.hide(a,{1.f,1}));a.alpha=.4f;auto n=a.writes;assert(l.restore(a)&&a.alpha==.4f&&a.writes==n);
 assert(l.hide(a,{.4f,1}));a.generation=2;n=a.writes;assert(l.restore(a)&&a.writes==n);
 assert(!l.hide(a,{1.f,1}));assert(!l.hide(a,{NAN,2}));assert(!l.hide(a,{0.f,2}));
 a.alpha=1;a.fail=true;assert(!l.hide(a,{1.f,2})&&!l.active&&a.alpha==1);
 std::cout<<"PASS back socket discrimination; 10000 hide/restore cycles; native changes; dead model; failed setter rollback\n";
}
