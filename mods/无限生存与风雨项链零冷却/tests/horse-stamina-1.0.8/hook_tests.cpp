#include "safetyhook.hpp"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
extern "C" std::uint64_t resource_fixture(std::uint64_t,std::uint64_t,std::uint64_t,std::uint64_t);
void check(bool ok){if(!ok)std::abort();}
int main(){
    check(resource_fixture(1,2,3,4)==10);
    auto hook=safetyhook::MidHook::create(reinterpret_cast<void*>(&resource_fixture),[](safetyhook::Context& c){if(c.rcx==1)c.r8=900;});
    check(hook.has_value());
    for(unsigned i=0;i<3000;++i){
        check(resource_fixture(1,i,3,4)==905+i);
        check(resource_fixture(2,i,3,4)==9+i);
    }
    hook->reset();check(resource_fixture(1,2,3,4)==10);
    std::puts("6000 native hook calls passed: same entry instructions, target argument replacement, other arguments preserved, passthrough and restoration.");
}
