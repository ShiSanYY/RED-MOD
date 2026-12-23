#ifdef NDEBUG
#undef NDEBUG
#endif
#include "campfire_wait_filter.hpp"
#include <array>
#include <cstring>
#include <cassert>
#include <cstdio>
int main(){
    using A=std::uintptr_t;constexpr A base=0x10000000;std::array<A,2> status{};std::array<unsigned char,0x70> actor{};
    A s=reinterpret_cast<A>(status.data()),a=reinterpret_cast<A>(actor.data());status={base+0x5a07c10,a};
    auto entity=[&](std::uint32_t n){std::memcpy(actor.data()+0x60,&n,4);};entity(7);
    auto read=[&](A p,void* to,std::size_t n){if(!((p>=s&&p+n<=s+sizeof(status))||(p>=a&&p+n<=a+actor.size())))return false;std::memcpy(to,reinterpret_cast<void*>(p),n);return true;};
    meditation::campfire::SaveGuard guard;meditation::campfire::Identity id{a,1,1};assert(guard.protect(id,7));
    auto exclude=[&](A caller){return meditation::campfire::exclude_wait_cleanup(read,base,caller,s,guard);};
    assert(exclude(base+0x27b73b5));assert(!exclude(base+0x27b73b6));entity(8);assert(!exclude(base+0x27b73b5));entity(7);
    status[0]=0;assert(!exclude(base+0x27b73b5));status[0]=base+0x5a07c10;
    assert(guard.retire(id));assert(!exclude(base+0x27b73b5));
    std::puts("PASS: only current owned actor at observed wait selector; other caller/type/entity and retired registration retain native behavior");
}
