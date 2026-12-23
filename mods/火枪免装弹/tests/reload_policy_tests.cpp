#include "reload_policy.hpp"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <initializer_list>
#include <limits>
int main(){
    const unsigned short animations[]{336,337,336,337,338,339,338,339};
    for(unsigned i=0;i<8;++i)assert(firearm::reload_entry(615+i,animations[i],animations[i]));
    for(unsigned i=0;i<868;++i)for(unsigned a=0;a<362;++a){
        const bool expected=i>=615&&i<=622&&animations[i-615]==a;
        assert(firearm::reload_entry(i,a,a)==expected);
        assert(!firearm::reload_entry(i,a,a+1));
    }
    assert(firearm::trial_speed(0,0,.016f,1.5f,2.66f)==1.5f);
    assert(firearm::trial_speed(1,0,.016f,1.5f,2.66f)==1.5f);
    assert(firearm::trial_speed(2,0,.016f,1.5f,2.66f)==1536.f);
    for(float dt:{0.f,-1.f,1.f,std::numeric_limits<float>::infinity()})assert(firearm::trial_speed(2,0,dt,1.5f,2.66f)==1.5f);
    assert(firearm::trial_speed(2,3,.016f,1.5f,2.66f)==1.5f);
    return 0;
}
