#include "safetyhook.hpp"
#include <windows.h>
#include <iostream>
#include <cstdint>

using Fn=std::uintptr_t(*)(std::uintptr_t,float,float,std::uintptr_t,std::uintptr_t);
Fn firearm_next{},meditation_next{};
unsigned original_calls{},firearm_calls{},meditation_calls{};
__attribute__((noinline)) std::uintptr_t target(std::uintptr_t a,float b,float c,std::uintptr_t d,std::uintptr_t e){
    ++original_calls;
    return a+std::uintptr_t((b+c)*100)+d+e;
}
__attribute__((noinline)) std::uintptr_t firearm(std::uintptr_t a,float b,float c,std::uintptr_t d,std::uintptr_t e){
    ++firearm_calls;
    return firearm_next(a,b,c,d,e);
}
__attribute__((noinline)) std::uintptr_t meditation(std::uintptr_t a,float b,float c,std::uintptr_t d,std::uintptr_t e){
    ++meditation_calls;
    return meditation_next(a,b,c,d,e);
}
int main(){
    Fn volatile invoke=&target;
    const auto expected=invoke(1,2.f,3.f,4,5);
    original_calls=0;
    auto first=safetyhook::InlineHook::create(&target,&firearm,safetyhook::InlineHook::StartDisabled);
    if(!first)return 1;
    auto first_hook=std::move(*first);firearm_next=first_hook.original<Fn>();
    if(!first_hook.enable())return 2;
    auto second=safetyhook::InlineHook::create(&target,&meditation,safetyhook::InlineHook::StartDisabled);
    if(!second)return 3;
    auto second_hook=std::move(*second);meditation_next=second_hook.original<Fn>();
    if(!second_hook.enable())return 4;
    const auto result=invoke(1,2.f,3.f,4,5);
    if(result!=expected||original_calls!=1||firearm_calls!=1||meditation_calls!=1)return 5;
    std::cout<<"PASS: meditation -> firearm -> original, exactly once, five-argument ABI preserved\n";
}
