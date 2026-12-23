#include "safetyhook.hpp"
#include <windows.h>
#include <array>
#include <cstring>
#include <iostream>
#undef NDEBUG
#include <cassert>
extern "C" {unsigned event_frame(std::uintptr_t,unsigned*,std::uintptr_t);extern unsigned char event_pre_site[],event_post_site[];}
unsigned phase{},pre_calls{},post_calls{},native_calls{};
constexpr std::uintptr_t map=0x123456789ULL;
void before(safetyhook::Context& c){assert(phase==0&&c.rbx==map);++phase;++pre_calls;SetLastError(77);}
void after(safetyhook::Context& c){std::uintptr_t actor{};std::memcpy(&actor,reinterpret_cast<void*>(c.rbp-0x29),8);assert(phase==2&&actor==map&&c.rbx==0&&c.rsi==1234&&c.rax==1234);++phase;++post_calls;}
extern "C" unsigned event_native(std::uintptr_t value,std::uintptr_t payload,unsigned mode,float blend){
    assert(phase==1&&value==map&&payload&&mode==1&&blend==3.25f);++phase;++native_calls;return 1234;
}
int main(){
    std::array<unsigned char,10> a{};std::array<unsigned char,6>b{};
    std::memcpy(a.data(),event_pre_site,a.size());std::memcpy(b.data(),event_post_site,b.size());
    assert((a==std::array<unsigned char,10>{0x4d,0x8b,0x68,0x08,0x41,0xbc,0xff,0xff,0xff,0xff}));
    assert((b==std::array<unsigned char,6>{0x48,0x8b,0x45,0x67,0x89,0x30}));
    std::array<float,3> payload{0,0,3.25f};
    std::array<std::uintptr_t,2> wrapper{0,std::uintptr_t(payload.data())};unsigned result{};
    for(unsigned order=0;order<2;++order){
        auto x=safetyhook::MidHook::create(event_pre_site,before,safetyhook::MidHook::StartDisabled);
        auto y=safetyhook::MidHook::create(event_post_site,after,safetyhook::MidHook::StartDisabled);
        assert(x&&y&&x->original_bytes().size()==10&&y->original_bytes().size()==6);
        if(order){assert(y->enable());assert(x->enable());}else{assert(x->enable());assert(y->enable());}
        for(unsigned i=0;i<10000;++i){phase=0;result=0;assert(event_frame(map,&result,std::uintptr_t(wrapper.data()))==1234&&result==1234&&phase==3);}
        assert(x->disable()&&y->disable());
        assert(!std::memcmp(a.data(),event_pre_site,a.size())&&!std::memcmp(b.data(),event_post_site,b.size()));
    }
    assert(pre_calls==20000&&post_calls==20000&&native_calls==20000);
    std::cout<<"PASS event exact 10/6 bytes, two enable orders, 20000 calls, RBX/saved actor/XMM3/native args/result store preserved and full restore\n";
}
