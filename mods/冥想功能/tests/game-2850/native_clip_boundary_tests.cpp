#include "native_clip_boundary.hpp"
#include "safetyhook.hpp"
#include <windows.h>
#include <iostream>
#include <stdexcept>
#include <limits>
using namespace meditation::native;
namespace {
void require(bool value,const char* message){if(!value)throw std::runtime_error(message);}
ClipClockSample current{0x11000,0x17000,0x18000,0x19000,100,0x377b9c4d,0,3.4f,3.49f,3.5f,0,0};
ClipClockExpectation expected{0x11000,0x18000,0x19000,100,0x377b9c4d,0,3.5f};
ClockAdvance original{};unsigned calls{},events{};DWORD thread{};
__attribute__((noinline)) std::uintptr_t advance(std::uintptr_t clock,float a,float b,std::uintptr_t flags,std::uintptr_t output){
    ++calls;thread=GetCurrentThreadId();
    require(clock==0x17000&&a==.02f&&b==.01f&&flags==0x10001&&output==0xabcde,"native ABI changed");
    current.previous=current.current;current.current=3.5f;SetLastError(1234);return output+7;
}
__attribute__((noinline)) std::uintptr_t replacement(std::uintptr_t clock,float a,float b,std::uintptr_t flags,std::uintptr_t output){
    return probe_advance(original,[](auto at,auto& out){out=current;return at==current.clock;},
        [](const auto&,const auto&){++events;},expected,clock,a,b,flags,output);
}
}
int main(){try{
    const auto before=current;auto after=before;after.previous=before.current;after.current=after.end;
    require(crossed_finite_boundary(before,after,expected,1,.01f,.01f),"valid native boundary refused");
    for(int i=0;i<12;++i){auto a=before,b=after;auto target=expected;std::uintptr_t flag=1;float delta=.01f;
        if(i==0)flag=0;if(i==1)a.current=a.end;if(i==2)b.current=3.49f;
        if(i==3)b.id++;if(i==4)b.resource++;if(i==5)b.player++;if(i==6)b.clock++;
        if(i==7)b.wrap=1;if(i==8)b.boundary_flag=1;if(i==9)b.previous=0;
        if(i==10)delta=std::numeric_limits<float>::quiet_NaN();if(i==11)target.channel=1;
        require(!crossed_finite_boundary(a,b,target,flag,delta,.01f),"foreign/wrapped/incomplete boundary accepted");
    }
    BoundaryWatch watch;require(watch.arm(before)&&!watch.arm(before),"watch generation reused");
    require(watch.matches(before.clock)&&!watch.matches(before.clock+1),"foreign clock selected");
    require(watch.finish(123)&&!watch.matches(before.clock),"watch not completed");
    BoundaryWatch cancelled;cancelled.arm(before);cancelled.cancel();require(!cancelled.finish(124),"cancelled watch completed");
    ClockAdvance volatile invoke=&advance;
    auto made=safetyhook::InlineHook::create(&advance,&replacement,safetyhook::InlineHook::StartDisabled);
    require(bool(made),"fixture hook creation failed");auto hook=std::move(*made);original=hook.original<ClockAdvance>();
    require(bool(hook.enable()),"fixture hook enable failed");
    require(invoke(0x17000,.02f,.01f,0x10001,0xabcde)==0xabcde + 7,"native return value changed");
    require(calls==1&&events==1&&thread==GetCurrentThreadId()&&GetLastError()==1234,"call count/thread/end delivery/error changed");
    require(bool(hook.disable()),"fixture hook restore failed");
    std::cout<<"PASS: exact native boundary rejects wrong IDs/players/channels/resources, wrap/replacement/NaN/disabled notification; real five-argument float ABI, return, thread, LastError and one original call preserved.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
