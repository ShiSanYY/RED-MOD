#define main native_fixture_main
#include "native_clip_trial_tests.cpp"
#undef main
#include "sequence_sit_handoff.hpp"
#include <thread>

namespace sit=meditation::sequence_sit;
namespace {
const sit::Identity identity{0x10000,0x20000,0x30000,0x40000,1};
const sit::Completion completed{true,true,true,true,true,0};
sit::Handoff live_handoff;
FixtureSubmit handoff_original{};
unsigned handoff_calls{};
DWORD handoff_thread{};
__attribute__((noinline)) std::uint32_t handoff_target(void*,const Request98* request){
    ++handoff_calls;handoff_thread=GetCurrentThreadId();return request->clip.name_key;
}
__attribute__((noinline)) std::uint32_t handoff_replacement(void* owner,const Request98* request){
    if(!live_handoff.candidate(101,true,false)||!live_handoff.reserve(request->channel,identity,101))return handoff_original(owner,request);
    const auto result=submit_clip_trial(api,true,*request,target,[&](const Request98& copy){return handoff_original(owner,&copy);});
    live_handoff.accepted(result.status==TrialStatus::SubmittedReplacement);return result.native_result;
}
}
int main(){
    if(native_fixture_main())return 1;
    try{
        for(int bit=0;bit<6;++bit){
            sit::Handoff h;auto proof=completed;
            if(bit==0)proof.started=false;if(bit==1)proof.menu_suppressed=false;
            if(bit==2)proof.cleanup_returned=false;if(bit==3)proof.finalizer_returned=false;
            if(bit==4)proof.current_context=false;if(bit==5)proof.reason=1;
            require(!h.arm(proof,identity,100),"partial/interrupted dance armed sit");
        }
        {sit::Handoff h;require(!h.candidate(100,true,false),"sit allowed before dance completion");
         require(!h.arm(completed,{},100),"missing owner accepted");}
        for(int change=0;change<5;++change){
            sit::Handoff h;require(h.arm(completed,identity,100),"arm failed");auto other=identity;
            if(change==0)++other.actor;if(change==1)++other.world;if(change==2)++other.manager;
            if(change==3)++other.system;if(change==4)++other.actor_handle;
            require(!h.reserve(0,other,101)&&h.state()==sit::Handoff::cancelled,"changed identity accepted");
        }
        {sit::Handoff h;h.arm(completed,identity,100);h.expire(10100);
         require(h.state()==sit::Handoff::cancelled&&!h.arm(completed,identity,20000),"timeout allowed restart");}
        for(int reason=0;reason<2;++reason){sit::Handoff h;h.arm(completed,identity,100);
            require(!h.candidate(101,reason!=0,reason==1)&&h.state()==sit::Handoff::cancelled,"focus/direction not cancelled");}
        {sit::Handoff h;h.arm(completed,identity,100);
         for(int i=0;i<256;++i)require(h.candidate(101,true,false),"premature candidate limit");
         require(!h.candidate(101,true,false)&&h.state()==sit::Handoff::cancelled,"unbounded candidates");}
        {sit::Handoff h;h.arm(completed,identity,100);require(h.reserve(0,identity,101),"channel0 refused");h.accepted(false);
         require(!h.reserve(1,identity,102)&&!h.arm(completed,identity,103),"native refusal retried");}
        {sit::Handoff h;std::thread producer([&]{require(h.arm(completed,identity,100),"cross-thread publication failed");});producer.join();
         require(h.reserve(1,identity,101),"published identity unavailable");h.accepted(true);
         require(!h.reserve(1,identity,101)&&h.reserve(0,identity,102),"channel reused or other rejected");h.accepted(true);
         require(h.state()==sit::Handoff::complete&&!h.arm(completed,identity,103),"repeat after completion");}
        auto hook=safetyhook::InlineHook::create(&handoff_target,&handoff_replacement,safetyhook::InlineHook::StartDisabled);
        require(bool(hook),"handoff fixture hook creation failed");handoff_original=hook->original<FixtureSubmit>();
        require(bool(hook->enable()),"handoff fixture hook enable failed");FixtureSubmit volatile invoke=&handoff_target;
        auto request=source();const auto before=request;
        require(invoke(nullptr,&request)==request.clip.name_key,"body changed before native finish");
        require(live_handoff.arm(completed,identity,100),"complete dance did not arm handoff");
        require(invoke(nullptr,&request)==target.name_key,"upper sit not submitted");
        require(invoke(nullptr,&request)==request.clip.name_key,"upper submitted twice");
        require(std::memcmp(&before,&request,sizeof request)==0,"incoming request mutated");
        request.channel=1;require(invoke(nullptr,&request)==target.name_key,"lower sit not submitted");
        require(invoke(nullptr,&request)==request.clip.name_key,"sit repeated after both channels");
        require(handoff_calls==5&&handoff_thread==GetCurrentThreadId(),"duplicate native calls or wrong thread");
        balanced();require(bool(hook->disable()),"fixture disable failed");
        std::cout<<"PASS: native completion proof, identity changes, focus/input/expiry/refusal, one attempt per channel, actual submit hook handoff and original-call preservation.\n";
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
