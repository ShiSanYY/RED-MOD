#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "safetyhook.hpp"
#include <array>
#undef NDEBUG
#include <cassert>
#include <cstring>
#include <iostream>
extern "C" {
    std::uintptr_t fixture_frame(void*);
    extern unsigned char fixture_pre[],fixture_post[],fixture_return[];
}
unsigned phase{},rounds{},idle_calls{};
std::array<std::uintptr_t,16> frame{};
void pre(safetyhook::Context& c){assert(phase==0&&c.r15==std::uintptr_t(frame.data()));phase=1;}
void post(safetyhook::Context& c){assert(phase==2&&c.r15==std::uintptr_t(frame.data()));phase=3;}
void idle(safetyhook::Context& c){assert(phase==2&&c.r15==std::uintptr_t(frame.data()));++idle_calls;}
extern "C" void fixture_native(void* self,std::uintptr_t second,std::uintptr_t third) {
    assert(phase==1&&self==frame.data()&&second==frame[12]&&third==frame[3]);
    assert(__builtin_return_address(0)==fixture_return);phase=2;++rounds;
}
int main() {
    constexpr unsigned char a[]={0x49,0x8b,0x57,0x60,0x49,0x8b,0x47,0x18};
    constexpr unsigned char b[]={0x0f,0x84,0xb5,0x00,0x00,0x00};
    assert(!std::memcmp(a,fixture_pre,8)&&!std::memcmp(b,fixture_post,6));
    auto h1=safetyhook::MidHook::create(fixture_pre,pre,safetyhook::MidHook::StartDisabled);
    auto h2=safetyhook::MidHook::create(fixture_post,post,safetyhook::MidHook::StartDisabled);
    assert(h1&&h2&&h1->original_bytes().size()==8&&h2->original_bytes().size()==6);
    assert(fixture_post-fixture_return==32);
    std::array<unsigned char,32> idle_window{};std::memcpy(idle_window.data(),fixture_return,32);
    assert(h1->enable()&&h2->enable());
    assert(!std::memcmp(idle_window.data(),fixture_return,32));
    auto h3=safetyhook::MidHook::create(fixture_return,idle,safetyhook::MidHook::StartDisabled);
    assert(h3&&h3->original_bytes().size()==8&&h3->enable());
    for(unsigned i=0;i<10000;++i){frame[3]=0x12340000+i;frame[5]=0x98760000+i;frame[12]=0x45670000+i;frame[14]=i%2;phase=0;assert(fixture_frame(frame.data())==frame[14]);assert(phase==3);}
    assert(rounds==10000&&idle_calls==10000);assert(h1->disable()&&h2->disable());
    // Existing idle hook stays live while our two hooks initialize again.
    assert(h1->enable()&&h2->enable());phase=0;frame[14]=0;assert(fixture_frame(frame.data())==0&&phase==3);
    assert(h1->disable()&&h2->disable()&&h3->disable());
    assert(!std::memcmp(a,fixture_pre,8)&&!std::memcmp(b,fixture_post,6));
    std::cout<<"PASS 10000 paired native-callsite fixtures: 8/6-byte boundaries, arguments, both conditional branches and flags, caller address, idle hook compatibility in both initialization orders, rollback\n";
}
