#include "boundary_vtable_slot.hpp"
#include "safetyhook.hpp"
#include <windows.h>
#include <xmmintrin.h>
#include <cstdint>
#include <cstdio>
#include <cstring>

using Fn=std::uintptr_t(*)(std::uintptr_t,float,float,std::uintptr_t,std::uintptr_t);
Fn firearm_next{},meditation_next{};
unsigned original_calls{},firearm_calls{},meditation_calls{};

__attribute__((noinline)) std::uintptr_t target(std::uintptr_t a,float b,float c,std::uintptr_t d,std::uintptr_t e){
    ++original_calls;return a+std::uintptr_t((b+c)*100)+d+e;
}
__attribute__((noinline)) std::uintptr_t firearm(std::uintptr_t a,float b,float c,std::uintptr_t d,std::uintptr_t e){
    ++firearm_calls;return firearm_next(a,b,c,d,e);
}
__attribute__((noinline)) std::uintptr_t meditation_callback(std::uintptr_t a,float b,float c,std::uintptr_t d,std::uintptr_t e){
    ++meditation_calls;return meditation_next(a,b,c,d,e);
}
#define REQUIRE(x) do { if(!(x)) {std::fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);return 1;} } while(0)

int run(bool firearm_first){
    unsigned char pristine[16]{};
    std::memcpy(pristine,reinterpret_cast<void*>(&target),sizeof(pristine));
    const auto initial_mxcsr=_mm_getcsr();
    auto direct=static_cast<Fn>(&target);
    const auto expected=direct(1,2.f,3.f,4,5);
    const auto expected_mxcsr=_mm_getcsr();
    _mm_setcsr(initial_mxcsr);
    auto* page=static_cast<void**>(VirtualAlloc(nullptr,4096,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE));
    REQUIRE(page);
    page[3]=reinterpret_cast<void*>(&target);
    DWORD old{};REQUIRE(VirtualProtect(page,4096,PAGE_READONLY,&old));
    auto* slot=reinterpret_cast<void* volatile*>(page+3);
    meditation_next=&target;
    original_calls=firearm_calls=meditation_calls=0;
    safetyhook::InlineHook first_hook;
    if(firearm_first){
        auto made=safetyhook::InlineHook::create(&target,&firearm,safetyhook::InlineHook::StartDisabled);
        REQUIRE(made);first_hook=std::move(*made);firearm_next=first_hook.original<Fn>();REQUIRE(first_hook.enable());
    }
    REQUIRE(meditation::boundary_vtable_slot::install(slot,reinterpret_cast<void*>(&target),reinterpret_cast<void*>(&meditation_callback)));
    if(!firearm_first)REQUIRE(std::memcmp(pristine,reinterpret_cast<void*>(&target),sizeof(pristine))==0);
    MEMORY_BASIC_INFORMATION info{};REQUIRE(VirtualQuery(page,&info,sizeof(info))==sizeof(info));
    REQUIRE(info.Protect==PAGE_READONLY && page[3]==reinterpret_cast<void*>(&meditation_callback));
    REQUIRE(!meditation::boundary_vtable_slot::install(slot,reinterpret_cast<void*>(&target),reinterpret_cast<void*>(&firearm)));
    REQUIRE(page[3]==reinterpret_cast<void*>(&meditation_callback));
    if(!firearm_first){
        auto made=safetyhook::InlineHook::create(&target,&firearm,safetyhook::InlineHook::StartDisabled);
        REQUIRE(made);first_hook=std::move(*made);firearm_next=first_hook.original<Fn>();REQUIRE(first_hook.enable());
    }
    // Firearm's exact code preflight may run before or after the slot change:
    // only its own hook changes the function entry, never the meditation slot.
    auto invoke=reinterpret_cast<Fn>(page[3]);
    SetLastError(1234);_mm_setcsr(initial_mxcsr);
    const auto result=invoke(1,2.f,3.f,4,5);
    REQUIRE(result==expected && original_calls==1 && firearm_calls==1 && meditation_calls==1);
    REQUIRE(GetLastError()==1234 && _mm_getcsr()==expected_mxcsr);
    REQUIRE(first_hook.disable());
    REQUIRE(VirtualFree(page,0,MEM_RELEASE));
    return 0;
}
int main(){
    if(run(true)||run(false))return 1;
    std::puts("PASS: both load orders, original and two callbacks once, five arguments/return and thread state preserved; unknown slot rejected");
}
