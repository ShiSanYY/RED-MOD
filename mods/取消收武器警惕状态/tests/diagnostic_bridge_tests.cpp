#include "native_bridge.hpp"
#include "safetyhook.hpp"
#include <windows.h>
#include <cstdio>
#include <cstdlib>
extern "C" {alignas(32) unsigned char fixture_vectors[512]{};void* alert_original_entry{};}
extern "C" void fixture_native();
extern "C" void fixture_mid();
extern "C" void fixture_probe(void*,void*);
extern "C" void fixture_hostile();
struct alignas(16) Snapshot {
    float result{},remainder{};std::uint32_t calls{},padding{};
    std::uint64_t r9{},rdx{},r8{},r11{},rax{},flags{};
    std::uint32_t error{},mxcsr{};std::uint8_t pad[0x38]{};std::uint8_t ymm[512]{};
    std::uint8_t fx[512]{};
};
unsigned selected{},calls{};
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"Failed line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
extern "C" void alert_before_step(alert::BridgeFrame* f) noexcept {
    ++calls;
    if(selected)f->rax=(f->rax&~std::uint64_t(255))|(selected-1);
    fixture_hostile();
}
int main(){
    for(unsigned i=0;i<512;++i)fixture_vectors[i]=static_cast<unsigned char>(i*13+27);
    float a=.25f,b=.125f,c=1.5f;
    std::memcpy(fixture_vectors+32,&a,4);std::memcpy(fixture_vectors+64,&b,4);std::memcpy(fixture_vectors+96,&c,4);
    Snapshot out{};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);const Snapshot base=out;
    auto h=safetyhook::InlineHook::create(reinterpret_cast<void*>(&fixture_native),&alert_bridge_entry,safetyhook::InlineHook::StartDisabled);
    CHECK(h.has_value());alert_original_entry=h->original<void*>();CHECK(h->enable().has_value());
    for(selected=0;selected<1;++selected)for(unsigned i=0;i<1000;++i){
        out={};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);
        if(out.r9!=base.r9||out.rdx!=base.rdx||out.r8!=base.r8||out.r11!=base.r11)
            std::fprintf(stderr,"mode=%u r9=%llx/%llx rdx=%llx/%llx r8=%llx/%llx r11=%llx/%llx\n",selected,out.r9,base.r9,out.rdx,base.rdx,out.r8,base.r8,out.r11,base.r11);
        CHECK(out.r9==base.r9&&out.rdx==base.rdx&&out.r8==base.r8&&out.r11==base.r11);
        CHECK(out.error==base.error&&out.mxcsr==base.mxcsr);
        CHECK(std::memcmp(out.fx+32,base.fx+32,128)==0);
        if(!selected){CHECK(std::memcmp(out.ymm,base.ymm,512)==0);CHECK(out.calls==1&&out.result==base.result&&out.rax==base.rax&&out.flags==base.flags);}
        else {CHECK(out.calls==1&&out.result==base.result);CHECK((out.rax&255)==selected-1);CHECK((out.rax&~std::uint64_t(255))==(base.rax&~std::uint64_t(255)));CHECK(std::memcmp(out.ymm,base.ymm,512)==0);}
    }
    CHECK(calls==1000);CHECK(h->disable().has_value());std::puts("1000 diagnostic entry bridge passthrough tests passed");
}
