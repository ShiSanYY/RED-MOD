#include "safetyhook.hpp"
#include <windows.h>
#include <cmath>
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
using Function=float(*)(std::uintptr_t,float,float,float,std::uintptr_t);
Function next{};unsigned calls{};bool boost{};
__attribute__((noinline,optnone)) float native_step(std::uintptr_t context,float elapsed,float delta,float speed,std::uintptr_t remainder){
    ++*reinterpret_cast<unsigned*>(context);
    *reinterpret_cast<float*>(remainder)=delta*.25f;
    SetLastError(321);
    return elapsed+delta*speed;
}
__attribute__((noinline)) float bridge(std::uintptr_t c,float e,float d,float s,std::uintptr_t r){
    ++calls;return next(c,e,d,boost?s*1024.f:s,r);
}
int main(){
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(&native_step),&bridge,safetyhook::InlineHook::StartDisabled);
    assert(made);next=made->original<Function>();assert(made->enable());
    Function volatile invoke=&native_step;unsigned count{};float rem{};
    const float a=invoke(std::uintptr_t(&count),.25f,.125f,1.5f,std::uintptr_t(&rem));
    assert(a==.4375f&&rem==.03125f&&count==1&&calls==1&&GetLastError()==321);
    boost=true;
    const float b=invoke(std::uintptr_t(&count),.25f,.125f,1.5f,std::uintptr_t(&rem));
    assert(b==192.25f&&count==2&&calls==2&&GetLastError()==321);
    assert(made->disable());
    const float c=invoke(std::uintptr_t(&count),.25f,.125f,1.5f,std::uintptr_t(&rem));
    assert(c==.4375f&&count==3&&calls==2);
    return 0;
}
