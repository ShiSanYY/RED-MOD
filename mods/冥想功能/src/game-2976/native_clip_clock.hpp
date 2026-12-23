#pragma once
#include "native_clip_trial.hpp"
#include <array>
#include <cstring>

namespace meditation::native {
// Read-only transcription of the verified holder/query chain. This observes
// an installed request, not an animation notification or reference release.
struct ClipClockSample {
    std::uintptr_t player{},clock{},name_space{},resource{};
    std::uint32_t id{0xffffffffu},key{};
    int channel{-1};
    float previous{},current{},end{};
    std::uint8_t wrap{},boundary_flag{};
};
template<class Memory> bool read_clip_clock(Memory& memory,std::uintptr_t base,
        std::uintptr_t receiver,std::uintptr_t expected_player,int channel,ClipClockSample& out,Request98* installed=nullptr){
    using Address=std::uintptr_t;
    if(channel<0||channel>1)return false;
    struct Link {Address at{},value{};};std::array<Link,20> links{};unsigned count{};
    auto ptr=[&](Address at,Address& value){
        if(count==links.size()||at<0x10000||at>0x800000000000ULL-8
            ||!memory.read(at,&value,8)||value<0x10000||value>=0x800000000000ULL)return false;
        links[count++]={at,value};return true;
    };
    Address player{},indirect{},holder{},clock{};std::uint8_t inactive{};
    if(!ptr(receiver+0x200,player)||player!=expected_player
        ||!memory.read(player+0x15,&inactive,1)||inactive
        ||!ptr(player+0x1c8,indirect)||!ptr(indirect+unsigned(channel)*0x20+8,holder)
        ||!ptr(holder+0x38,clock))return false;
    std::array<Address,4> seen{};bool found{};
    for(unsigned depth=0;depth<seen.size();++depth){
        for(unsigned i=0;i<depth;++i)if(seen[i]==clock)return false;
        seen[depth]=clock;Address table{},query{};
        if(!ptr(clock,table)||!ptr(table+0x38,query))return false;
        if(table==base+0x5b628b0&&query==base+0x2e6d1b0){found=true;break;}
        if(table!=base+0x5b625f0||query!=base+0x2e67300||!ptr(clock+0x98,clock))return false;
    }
    if(!found)return false;
    std::array<std::uint8_t,0xc2> first{},second{};
    if(!memory.read(clock+0x50,first.data(),first.size()))return false;
    for(unsigned i=0;i<count;++i){Address value{};if(!memory.read(links[i].at,&value,8)||value!=links[i].value)return false;}
    if(!memory.read(player+0x15,&inactive,1)||inactive
        ||!memory.read(clock+0x50,second.data(),second.size()))return false;
    // Include the time fields, not just a reusable clock address, in the
    // double-read check. This detects mutation; it is not a cross-thread lock.
    if(std::memcmp(first.data(),second.data(),first.size())!=0)return false;
    Request98 request{};std::memcpy(&request,first.data(),sizeof(request));
    if(request.channel!=channel||request.record_id==0xffffffffu||!request.clip.name_space||!request.clip.resource)return false;
    ClipClockSample sample{};sample.player=player;sample.clock=clock;sample.channel=channel;
    sample.name_space=Address(request.clip.name_space);sample.resource=Address(request.clip.resource);
    sample.id=request.record_id;sample.key=request.clip.name_key;
    std::memcpy(&sample.end,first.data()+0xa0,4);
    std::memcpy(&sample.previous,first.data()+0xac,4);
    std::memcpy(&sample.current,first.data()+0xb0,4);
    sample.wrap=first[0x41];sample.boundary_flag=first[0xc1];
    if(!std::isfinite(sample.end)||!std::isfinite(sample.previous)||!std::isfinite(sample.current)
        ||sample.end<=0||sample.end>30||sample.current<0||sample.current>sample.end+1)return false;
    out=sample;if(installed)*installed=request;return true;
}

struct ClipClockExpectation {
    std::uintptr_t player{},name_space{},resource{};
    std::uint32_t id{0xffffffffu},key{};int channel{-1};float end{};
};
inline bool matches_clock(const ClipClockSample& sample,const ClipClockExpectation& expected){
    return expected.id!=0xffffffffu&&sample.player==expected.player&&sample.channel==expected.channel
        &&sample.id==expected.id&&sample.key==expected.key&&sample.resource==expected.resource
        &&sample.name_space==expected.name_space&&std::fabs(sample.end-expected.end)<0.0001f;
}
// The update thread owns this tracker. Sparse observations never manufacture
// NaturalEnd: a missing/replaced ID and timeout are separate outcomes.
class ClipClockEvidence {
    ClipClockExpectation expected_{};bool started_{},replaced_{},end_seen_{};int last_bucket_{-1};
public:
    enum Event {none,installed,progress,finite_end_sample,replaced};
    explicit ClipClockEvidence(ClipClockExpectation expected):expected_(expected){}
    Event observe(const ClipClockSample& sample){
        if(replaced_||sample.channel!=expected_.channel||sample.player!=expected_.player)return none;
        if(!matches_clock(sample,expected_)){
            if(!started_)return none;
            replaced_=true;return replaced;
        }
        if(!started_){started_=true;last_bucket_=0;return installed;}
        if(!end_seen_&&sample.wrap==0&&sample.boundary_flag==0
            &&sample.current+1.1920928955078125e-7f>=sample.end
            &&sample.current>=sample.previous){end_seen_=true;return finite_end_sample;}
        const int bucket=int(sample.current/sample.end*4);
        if(bucket>last_bucket_){last_bucket_=bucket;return progress;}
        return none;
    }
    bool started()const{return started_;}
    bool end_seen()const{return end_seen_;}
    bool replaced_seen()const{return replaced_;}
};
} // namespace meditation::native
