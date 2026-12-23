#include "gesture_resolver.hpp"
#include "gesture_request.hpp"
#include "body_follow.hpp"
#include "safetyhook.hpp"
#undef NDEBUG
#include <cassert>
#include <cstring>
#include <iostream>
using namespace meditation::native;
unsigned refs{},names{},calls{};bool expected_flag{};
void** assign_ref(void** p,void*const* v){if(*p)--refs;*p=*v;if(*p)++refs;return p;}
void** assign_name(void** p,void*const* v){if(*p)--names;*p=*v;if(*p)++names;return p;}
std::uint32_t release_ref(void** p){if(*p)--refs;*p=nullptr;return refs;}
void release_name(void** p){if(*p)--names;*p=nullptr;}
Request98* copy_request(Request98* a,const Request98* b){*a=*b;names++;refs+=bool(a->clip.resource)+bool(a->reference70)+bool(a->reference80);return a;}
RequestApi api{reinterpret_cast<void*>(1),copy_request,assign_name,assign_ref,release_ref,release_name};
using Submit=std::uint32_t(*)(std::uintptr_t,const Request98*,bool);
extern "C" std::uint32_t gesture_fixture(std::uintptr_t,const Request98*,bool);
Submit original{};Request98 baseline{};SelectedClip target{reinterpret_cast<void*>(2),reinterpret_cast<void*>(3),0x687aaa19,8};
extern "C" std::uint32_t gesture_native_fixture(std::uintptr_t player,const Request98* r,bool flag){
    ++calls;assert(player==0x12345678&&flag==expected_flag);
    auto expected=baseline;expected.clip.name_space=target.name_space;expected.clip.resource=target.resource;expected.clip.name_key=target.name_key;
    expected.start=expected.current=expected.previous=0;expected.end=8;
    assert(!std::memcmp(r,&expected,sizeof(expected)));
    return flag?0xabcdef12:0xffffffff;
}
std::uint32_t replacement(std::uintptr_t player,const Request98* r,bool flag){
    OwnedRequestCopy copy(api,*r);lantern::replace_gesture(copy.get(),target,api);
    return original(player,&copy.get(),flag);
}
int main(){
    assert(name_hash(idle_path)==0x687aaa19);
    assert(empty_hand_path("character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_base_std_aim_f_5_stt_handr_00.paa"));
    assert(!empty_hand_path("character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_base_std_lantern_ing_handl_00.paa"));
    auto hook=safetyhook::InlineHook::create(reinterpret_cast<void*>(&gesture_fixture),reinterpret_cast<void*>(&replacement),safetyhook::InlineHook::StartDisabled);
    assert(hook&&hook->original_bytes().size()==7);original=hook->original<Submit>();assert(hook->enable());
    for(unsigned i=0;i<10000;++i){
        std::memset(&baseline,0x5a,sizeof(baseline));baseline.clip.name_space=reinterpret_cast<void*>(4);baseline.clip.resource=reinterpret_cast<void*>(5);
        baseline.reference70=i%2?reinterpret_cast<void*>(6):nullptr;baseline.reference80=i%3?reinterpret_cast<void*>(7):nullptr;
        baseline.flags40[1]=i%2;baseline.channel=i%2;baseline.record_id=i;
        auto untouched=baseline;expected_flag=i%2;
        assert(gesture_fixture(0x12345678,&baseline,expected_flag)==(expected_flag?0xabcdef12u:0xffffffffu));
        assert(!std::memcmp(&baseline,&untouched,sizeof(baseline)));assert(refs==0&&names==0);
    }
    assert(calls==10000&&hook->disable());
    for(unsigned i=0;i<10000;++i){
        auto source=baseline,body=baseline;body.channel=1;body.source_group=1;body.source_id=55;body.record_id=999;
        source.reference80=i%2?reinterpret_cast<void*>(8):nullptr;
        body.reference80=i%3?reinterpret_cast<void*>(9):nullptr;body.flag88=i%2;
        auto untouched_source=source;
        body.clip.name_space=target.name_space;body.clip.resource=target.resource;body.clip.name_key=0x1234;
        body.current=i*.1f;body.previous=body.current-.05f;body.rate=.75f;body.flags40[1]=i%2;
        auto expected=source;expected.clip=body.clip;expected.rate=body.rate;expected.start=body.start;expected.end=body.end;
        expected.current=body.current;expected.previous=body.previous;std::memcpy(expected.flags40,body.flags40,5);
        expected.reference80=body.reference80;expected.flag88=body.flag88;
        std::uint32_t mask=0x1571;std::memcpy(expected.parameters48+0x18,&mask,4);
        {OwnedRequestCopy owned(api,source);lantern::follow_body(owned.get(),body,mask,api);
         assert(!std::memcmp(&owned.get(),&expected,sizeof(expected)));}
        assert(refs==0&&names==0&&!std::memcmp(&source,&untouched_source,sizeof(source)));
    }
    assert(lantern::ordinary_body("character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_00.paa"));
    assert(!lantern::ordinary_body("character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_base_std_lantern_ing_handl_00.paa"));
    assert(!lantern::ordinary_body("character/motion/1_pc/1_phm/cd_phm_basic_00_00_sit_std_meditation_ing_02.paa"));
    std::cout<<"PASS 10000 native submit fixtures plus 10000 full-body follow copies; 7-byte boundary; player/request/bool ABI; source immutable; native rejection propagation; body phase/loop following; full mask only; upper owner/channel/record preserved; reference cleanup\n";
}
