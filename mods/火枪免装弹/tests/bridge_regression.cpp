#include "native_bridge.hpp"
#include "reload_policy.hpp"
#include "safetyhook.hpp"
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <array>
extern "C" {alignas(32) unsigned char fixture_vectors[512]{};void* firearm_original_entry{};}
extern "C" void fixture_native();
extern "C" void fixture_probe(void*,void*);
extern "C" void fixture_hostile();
struct alignas(16) Snapshot {
    float result{},remainder{};std::uint32_t calls{},padding{};
    std::uint64_t r9{},rdx{},r8{},r11{},rax{},flags{};
    std::uint32_t error{},mxcsr{};std::uint8_t pad[0x38]{};std::uint8_t ymm[512]{};
    std::uint8_t fx[512]{};
};
static_assert(offsetof(Snapshot,ymm)==0x80);
unsigned callback_count{},test_mode{};
#define CHECK(x) do {if(!(x)){std::fprintf(stderr,"FAILED line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
extern "C" void firearm_before_step(firearm::BridgeFrame* frame) noexcept {
    ++callback_count;
    CHECK(frame->r9==frame->fifth);
    CHECK(frame->scalar(1)==.25f&&frame->scalar(2)==.125f&&frame->scalar(3)==1.5f);
    frame->scalar(3,firearm::trial_speed(test_mode,frame->scalar(1),frame->scalar(2),frame->scalar(3),2.66f));
    fixture_hostile(); // Deliberately corrupt volatile GPRs, all YMMs, x87, MXCSR and LastError.
}
int main(){
    for(unsigned i=0;i<sizeof(fixture_vectors);++i)fixture_vectors[i]=static_cast<unsigned char>((i*13+27)&255);
    float a=.25f,b=.125f,c=1.5f;
    std::memcpy(fixture_vectors+32,&a,4);std::memcpy(fixture_vectors+64,&b,4);std::memcpy(fixture_vectors+96,&c,4);
    Snapshot out{};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);const Snapshot baseline=out;
    CHECK(out.r9==std::uintptr_t(&out.remainder));CHECK(out.calls==1&&out.result==.4375f&&out.error==0x1234);
    auto hook=safetyhook::InlineHook::create(reinterpret_cast<void*>(&fixture_native),&firearm_bridge_entry,safetyhook::InlineHook::StartDisabled);
    CHECK(hook.has_value());firearm_original_entry=hook->original<void*>();CHECK(hook->enable().has_value());
    for(unsigned mode=0;mode<3;++mode){
        test_mode=mode;
        for(unsigned i=0;i<1000;++i){
            out={};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);
            CHECK(out.r9==baseline.r9&&out.rdx==baseline.rdx&&out.r8==baseline.r8&&out.r11==baseline.r11&&out.rax==baseline.rax);
            CHECK(out.calls==1&&out.remainder==baseline.remainder&&out.flags==baseline.flags&&out.error==baseline.error&&out.mxcsr==baseline.mxcsr);
            CHECK(std::memcmp(out.fx,baseline.fx,24)==0&&std::memcmp(out.fx+32,baseline.fx+32,128)==0);
            if(mode!=2)CHECK(std::memcmp(out.ymm,baseline.ymm,512)==0&&out.result==baseline.result);
            else {
                CHECK(out.result==192.25f);
                // Only xmm0 result and xmm3 low scalar differ after native execution.
                auto expected=baseline;float speed=1536.f,result=192.25f;
                std::memcpy(expected.ymm,&result,4);std::memcpy(expected.ymm+96,&speed,4);
                CHECK(std::memcmp(out.ymm,expected.ymm,512)==0);
            }
        }
    }
    CHECK(callback_count==3000);CHECK(hook->disable().has_value());
    out={};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);CHECK(std::memcmp(&out,&baseline,sizeof(out))==0);
    std::puts("PASS: 3000 real-hook calls preserve hidden R9, volatile GPRs, flags, all YMM lanes, MXCSR, LastError, fifth arg and single native call; disable restores baseline.");
}
