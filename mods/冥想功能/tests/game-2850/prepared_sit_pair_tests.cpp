#define main native_fixture_main
#include "native_clip_trial_tests.cpp"
#undef main
#include "prepared_sit_pair.hpp"

int main(){
    if(native_fixture_main())return 1;
    try{
        const auto receiver=std::uintptr_t(0x10000);const auto thread=GetCurrentThreadId();
        const std::array<SelectedClip,2> targets{target,target};
        auto lower=source();lower.channel=1;lower.source_id=0x87654321;
        {
            PreparedSitPair pair;auto upper=source();
            require(pair.capture(api,upper,receiver,thread),"upper capture failed");
            require(!pair.ready()&&!pair.capture(api,upper,receiver,thread),"duplicate/missing channel accepted");
            require(!pair.capture(api,lower,receiver+1,thread),"foreign receiver accepted");
            require(!pair.capture(api,lower,receiver,thread+1),"foreign thread accepted");
            unsigned calls{};
            require(pair.dispatch(api,targets,receiver,thread,[&](auto,const auto&){++calls;return 1u;}).calls==0,"incomplete pair submitted");
            require(pair.capture(api,lower,receiver,thread)&&pair.ready(),"lower capture failed");
            upper.clip.resource=nullptr;upper.clip.name_space=nullptr;upper.source_id=0;
            require(pair.source(0).clip.resource==&old_clip&&pair.source(0).source_id==0x11223344,"borrowed caller request retained");
            require(old_clip.count==3&&old_name.count==3,"templates do not hold native references");
            require(pair.dispatch(api,targets,receiver,thread+1,[&](auto,const auto&){++calls;return 1u;}).calls==0,"cross-thread dispatch allowed");
            auto result=pair.dispatch(api,targets,receiver,thread,[&](auto owner,const Request98& request){
                require(owner==receiver&&request.channel==int(calls),"pair order/receiver changed");
                require(request.clip.resource==&sit_clip&&request.clip.name_key==target.name_key&&request.record_id==0xffffffffu,"wrong sit/new ID");
                require(request.source_id==(calls?0x87654321u:0x11223344u),"per-channel native parameters lost");
                ++calls;return 100u+request.channel;
            });
            require(calls==2&&result.calls==2&&result.channels[0].native_result==100&&result.channels[1].native_result==101,"pair not submitted exactly once");
            require(!pair.ready()&&!pair.capture(api,source(),receiver,thread),"spent pair reused");balanced();
        }
        for(int failure=0;failure<2;++failure){
            PreparedSitPair pair;pair.capture(api,source(),receiver,thread);pair.capture(api,lower,receiver,thread);
            unsigned calls{};auto result=pair.dispatch(api,targets,receiver,thread,[&](auto,const auto&){return calls++==unsigned(failure)?0xffffffffu:100u;});
            require(calls==unsigned(failure+1)&&result.calls==calls,"native refusal retried or ignored");balanced();
        }
        {PreparedSitPair pair;pair.capture(api,source(),receiver,thread);pair.clear();balanced();}
        {PreparedSitPair pair;pair.capture(api,source(),receiver,thread);pair.capture(api,lower,receiver,thread);
         bool threw=false;try{pair.dispatch(api,targets,receiver,thread,[](auto,const auto&)->std::uint32_t{throw std::runtime_error("fixture");});}
         catch(const std::runtime_error&){threw=true;}require(threw,"fixture exception missing");balanced();}
        std::cout<<"PASS: paired native templates own references, preserve channel-specific parameters, refuse missing/foreign input, submit consecutively once on owner thread, release on cancel/refusal/fixture exception.\n";
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}
}
