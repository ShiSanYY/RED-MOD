#ifdef NDEBUG
#undef NDEBUG
#endif
#include "campfire_detached.hpp"
#include <cassert>
#include <cstring>
#include <array>
#include <cstdio>
int main(){
    using A=std::uintptr_t;std::array<unsigned char,0x200> actor{},table{};std::array<unsigned char,0x500> tf{};
    A a=reinterpret_cast<A>(actor.data()),t=reinterpret_cast<A>(table.data()),f=reinterpret_cast<A>(tf.data()),base=0x10000000;
    auto put=[](A p,auto v){std::memcpy(reinterpret_cast<void*>(p),&v,sizeof(v));};
    auto read=[&](A p,void* out,std::size_t n){bool valid=(p>=a&&p+n<=a+actor.size())||(p>=t&&p+n<=t+table.size())||(p>=f&&p+n<=f+tf.size());if(valid)std::memcpy(out,reinterpret_cast<void*>(p),n);return valid;};
    meditation::campfire::Identity id{a,123,1};
    put(a,base+0x5a05648);put(a+0x60,7u);put(a+0x5e,std::uint16_t{0x20});put(a+0x68,t);put(t+0x1a0,f);put(f,base+0x5a14700);
    assert(meditation::campfire::detached(read,base,id,7));
    put(f+0x4e8,A{123});assert(!meditation::campfire::detached(read,base,id,7));put(f+0x4e8,A{});
    put(a+0x60,8u);assert(!meditation::campfire::detached(read,base,id,7));put(a+0x60,7u);
    put(a+0x5e,std::uint16_t{0x10});assert(!meditation::campfire::detached(read,base,id,7));
    std::puts("PASS: detached lease eligibility; scene still attached, reused entity, active state rejected");
}
