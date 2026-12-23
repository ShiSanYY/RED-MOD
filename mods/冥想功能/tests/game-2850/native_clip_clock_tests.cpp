#include "native_clip_clock.hpp"
#include <vector>
#include <iostream>
#include <limits>
#include <stdexcept>
using namespace meditation::native;
void require(bool value,const char* message){if(!value)throw std::runtime_error(message);}
struct Memory {
    std::vector<std::uint8_t> data=std::vector<std::uint8_t>(0x20000);
    bool mutate{},cycle{},deny{};unsigned clock_reads{};
    template<class T>void put(std::uintptr_t at,T value){std::memcpy(data.data()+at-0x10000,&value,sizeof(value));}
    bool read(std::uintptr_t at,void* out,std::size_t size){
        if(deny||at<0x10000||at+size>0x30000)return false;
        std::memcpy(out,data.data()+at-0x10000,size);
        if(at==0x17050&&++clock_reads==2&&mutate)static_cast<std::uint8_t*>(out)[0xb0]^=1;
        return true;
    }
};
Memory fixture(){
    Memory m;auto p=[&](auto at,std::uintptr_t value){m.put(at,value);};
    p(0x10200,0x11000);p(0x111c8,0x12000);p(0x12008,0x13000);p(0x13038,0x14000);
    // Choose base so known query/vtable RVAs fit synthetic memory.
    // Pointer locations containing the real vtable need a sparse reader below.
    p(0x14098,0x17000);
    Request98 r{};r.channel=0;r.clip={reinterpret_cast<void*>(0x18000),0x377b9c4d,0,reinterpret_cast<void*>(0x19000)};r.record_id=100;r.end=3.5;
    std::memcpy(m.data.data()+0x7050,&r,sizeof(r));
    m.put(0x170f0,3.5f);m.put(0x170fc,1.0f);m.put(0x17100,1.1f);
    return m;
}
struct Reader:Memory {
    static constexpr std::uintptr_t base=0x140000000;
    bool cycle{},unknown{},wrong_player{};
    Reader(){static_cast<Memory&>(*this)=fixture();}
    bool read(std::uintptr_t at,void* out,std::size_t n){
        std::uintptr_t value{};bool custom=true;
        if(at==0x14000)value=base+0x5a49de0;
        else if(at==base+0x5a49de0+0x38)value=base+0x2d94fc0;
        else if(at==0x17000)value=base+0x5a49ef0;
        else if(at==base+0x5a49ef0+0x38)value=base+(unknown?0x999:0x2d9ad90);
        else if(at==0x14098&&cycle)value=0x14000;
        else custom=false;
        if(custom&&n==8){std::memcpy(out,&value,8);return true;}
        return Memory::read(at,out,n);
    }
};
int main(){try{
    ClipClockSample sample{};Reader reader;Request98 installed{};
    require(read_clip_clock(reader,Reader::base,0x10000,0x11000,0,sample,&installed),"valid clock refused");
    require(installed.record_id==sample.id&&std::uintptr_t(installed.clip.resource)==sample.resource&&installed.channel==sample.channel,"installed request differs from validated clock");
    require(sample.id==100&&sample.current==1.1f&&sample.end==3.5f&&sample.clock==0x17000,"wrong clock fields");
    for(int failure=0;failure<7;++failure){Reader bad;
        if(failure==0)bad.mutate=true;
        if(failure==1)bad.cycle=true;
        if(failure==2)bad.unknown=true;
        if(failure==3)bad.put(0x11015,std::uint8_t(1));
        if(failure==4)bad.put(0x17100,std::numeric_limits<float>::quiet_NaN());
        if(failure==5)bad.put(0x170e0,0xffffffffu);
        if(failure==6)bad.deny=true;
        require(!read_clip_clock(bad,Reader::base,0x10000,0x11000,0,sample),"unsafe clock accepted");
    }
    {Reader bad;require(!read_clip_clock(bad,Reader::base,0x10000,0x11001,0,sample),"foreign player accepted");}
    ClipClockExpectation expected{0x11000,0x18000,0x19000,100,0x377b9c4d,0,3.5f};
    ClipClockEvidence gate(expected);reader=Reader{};require(read_clip_clock(reader,Reader::base,0x10000,0x11000,0,sample),"sample missing");
    auto foreign=sample;foreign.id=99;require(gate.observe(foreign)==ClipClockEvidence::none,"preinstall idle became interruption");
    require(gate.observe(sample)==ClipClockEvidence::installed,"install ID not bound");
    sample.current=3.5f;sample.previous=3.4f;sample.wrap=1;
    require(gate.observe(sample)!=ClipClockEvidence::finite_end_sample&&!gate.end_seen(),"wrap became finite end");
    sample.wrap=0;sample.boundary_flag=1;
    require(gate.observe(sample)!=ClipClockEvidence::finite_end_sample,"unclassified boundary flag accepted");
    sample.boundary_flag=0;
    require(gate.observe(sample)==ClipClockEvidence::finite_end_sample&&gate.end_seen(),"finite end sample lost");
    require(gate.observe(sample)!=ClipClockEvidence::finite_end_sample,"end sample repeated");
    require(gate.observe(foreign)==ClipClockEvidence::replaced&&gate.replaced_seen(),"replacement not distinguished");
    ClipClockEvidence early(expected);sample.current=1;early.observe(sample);
    require(early.observe(foreign)==ClipClockEvidence::replaced&&!early.end_seen(),"early replacement manufactured end");
    std::cout<<"PASS: native clock chain, mutation/cycle/type/player/invalid/NaN/read rejection; exact submitted ID binding, sparse progress, finite end distinct from wrap/replacement and notification.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
