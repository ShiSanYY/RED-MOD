#include "native_api.hpp"
#include <iostream>
#undef NDEBUG
#include <cassert>
using namespace mounted;
unsigned calls{};Address wanted{},parent_address{};bool invalid{},replace_parent{};
Transform expected;
const Transform* native_get(Address entity,Transform* out){
    assert(entity==wanted);++calls;*out=expected;
    if(invalid)out->position[0]=NAN;
    if(replace_parent)*reinterpret_cast<std::uint64_t*>(parent_address+0x200)=999;
    return out;
}
template<class T>void put(Address address,const T& value){std::memcpy(reinterpret_cast<void*>(address),&value,sizeof(value));}
int main(){
    std::array<unsigned char,0x300> root{},parent{},reference{};
    wanted=Address(root.data());parent_address=Address(parent.data());auto ref=Address(reference.data());
    Address base=Address(&native_get)-0x26d37c0;
    for(auto node:{wanted,parent_address}){
        put(node,base+0x557e0c0);put(node+0x1cc,Transform{});
        put(node+0x1a0,std::array<unsigned char,3>{1,1,1});put(node+0x200,std::uint64_t(123));
    }
    put(wanted+0x80,ref);put(ref+8,parent_address+0x28);put(wanted+0x1a0,std::array<unsigned char,3>{1,1,0});
    Snapshot s{};s.horse_root=wanted;s.horse_needs_world=true;
    Memory memory;assert((View<Memory>{memory,base}.horse_chain(wanted,s.horse_hierarchy)));
    expected.position={99,44,-99};expected.tile={-11,2};expected.rotation={0,.7071067812f,0,.7071067812f};
    NativeApi api{base};assert(api.resolve_horse(s));assert(calls==1&&!s.horse_needs_world&&same_pose(s.horse_pose,expected));
    assert(api.resolve_horse(s)&&calls==1); // Flat/previously resolved path doesn't invoke the getter.
    s.horse_needs_world=true;invalid=true;assert(!api.resolve_horse(s)&&s.horse_needs_world&&calls==2);invalid=false;
    replace_parent=true;assert(!api.resolve_horse(s)&&s.horse_needs_world&&calls==3);replace_parent=false;
    assert(!api.resolve_horse(s)&&calls==3); // Changed identity rejected before calling native code.
    std::cout<<"PASS parented horse calls verified world getter once; local coordinates never accepted, invalid world and parent replacement refused\n";
}
