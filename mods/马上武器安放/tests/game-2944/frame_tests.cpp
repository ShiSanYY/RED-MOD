#include "safetyhook.hpp"
#include <windows.h>
#include <array>
#include <cstring>
#include <iostream>
#undef NDEBUG
#include <cassert>
extern "C" {unsigned mount_frame(void*,void*);extern unsigned char mount_pre[],mount_post[],old_bow_pre[],old_bow_post[],old_lantern_pre[],old_lantern_post[],old_skill[];}
unsigned phase{},originals{};std::array<unsigned,7> calls{};
std::array<std::uintptr_t,16> frame{};std::array<unsigned char,128> data{};
void cb(unsigned i,safetyhook::Context& c){assert(c.r13==std::uintptr_t(frame.data()));assert(phase==i);++calls[i];++phase;}
void pre(safetyhook::Context& c){cb(0,c);}void bp(safetyhook::Context& c){cb(1,c);}void lp(safetyhook::Context& c){cb(2,c);}
void sk(safetyhook::Context& c){cb(3,c);}void la(safetyhook::Context& c){cb(4,c);}void ba(safetyhook::Context& c){cb(5,c);}void post(safetyhook::Context& c){cb(6,c);}
extern "C" unsigned mount_native(std::uintptr_t self,float value){
    assert(phase==3&&self==frame[3]&&value==3.25f);assert(__builtin_return_address(0)==old_skill);++originals;return frame[0];
}
int main(){
    float f=3.25f;std::memcpy(data.data()+0x64,&f,4);frame[3]=0x12345678;frame[12]=std::uintptr_t(data.data());
    std::array<void*,7> sites={mount_pre,old_bow_pre,old_lantern_pre,old_skill,old_lantern_post,old_bow_post,mount_post};
    std::array<safetyhook::MidHookFn,7> callbacks={pre,bp,lp,sk,la,ba,post};
    std::array<unsigned,7> spans={9,9,8,9,6,8,7};
    std::array<std::array<unsigned char,16>,7> original{};
    for(unsigned i=0;i<7;++i)std::memcpy(original[i].data(),sites[i],spans[i]);
    for(unsigned order=0;order<2;++order){std::array<safetyhook::MidHook,7> hooks;
        const std::array<unsigned,7> sequence=order==0?std::array<unsigned,7>{0,6,1,2,3,4,5}:std::array<unsigned,7>{1,2,3,4,5,0,6};
        for(auto i:sequence){assert(!std::memcmp(original[i].data(),sites[i],spans[i]));
            auto h=safetyhook::MidHook::create(sites[i],callbacks[i],safetyhook::MidHook::StartDisabled);
            assert(h&&h->original_bytes().size()==spans[i]);hooks[i]=std::move(*h);assert(hooks[i].enable());}
        for(unsigned i=0;i<10000;++i){phase=0;frame[0]=i%2;assert(mount_frame(frame.data(),data.data())==frame[0]);assert(phase==7);}
        for(auto& h:hooks)assert(h.disable());
        for(unsigned i=0;i<7;++i)assert(!std::memcmp(original[i].data(),sites[i],spans[i]));
    }
    for(auto n:calls)assert(n==20000);assert(originals==20000);
    std::cout<<"PASS two load orders, 20000 frames, seven distinct callbacks and native call once, XMM argument/flags/return address/RIP-relative relocation and full byte restoration\n";
}
