#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <iostream>
#include <map>
#include <thread>
#include <vector>
#include <stdexcept>
#include "safetyhook.hpp"
#include "sequence_observer.hpp"
using namespace meditation::sequence_observer;
void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
struct FakeMemory {
    std::map<Address,std::uint8_t> bytes;
    template<class T>void put(Address at,const T& value){auto p=reinterpret_cast<const std::uint8_t*>(&value);for(std::size_t i=0;i<sizeof(value);++i)bytes[at+i]=p[i];}
    bool read(Address at,void* out,std::size_t n) noexcept {
        for(std::size_t i=0;i<n;++i)if(!bytes.contains(at+i))return false;
        for(std::size_t i=0;i<n;++i)static_cast<std::uint8_t*>(out)[i]=bytes[at+i];return true;
    }
};
struct LocalMemory {bool read(Address p,void* out,std::size_t n){SIZE_T done{};return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(p),out,n,&done)&&done==n;}};
Address base=0x140000000, world=0x20000, actors=0x30000, user=0x40000, actor=0x50000, table=0x60000,component=0x70000,manager=0x80000,request_address=0x90000;
FakeMemory fixture(){
    FakeMemory m;m.put(base+0x6c2d9f0,world);m.put(world+0x30,actors);m.put(actors+0x58,user);m.put(user+0xd8,actor);
    m.put(actor,base+0x54778f8);m.put(actor+0x68,table);m.put(table+21*8,component);m.put(component,base+0x54b4ec8);
    m.put(component+0x18,manager);m.put(manager,base+0x54ba6f0);m.put(manager+0x18,actor);
    Request r{};std::uint32_t id=0xa0100005;std::memcpy(r.data(),&id,4);r[0x10]=8;r[0x11]=4;m.put(actor+0x60,id);m.put(request_address,r);return m;
}
Submit original{};Record observed{};unsigned calls{};DWORD thread{};Address got[4]{};
__attribute__((noinline)) Address target(Address a,Address b,Address c,Address d){
    ++calls;thread=GetCurrentThreadId();got[0]=a;got[1]=b;got[2]=c;got[3]=d;
    auto r=reinterpret_cast<std::uint8_t*>(c);r[0x50]=0x19;*reinterpret_cast<std::uint32_t*>(b)=0x12345678;
    return b;
}
__attribute__((noinline)) Address replacement(Address a,Address b,Address c,Address d){
    LocalMemory m;return forward(original,m,observed,a,b,c,d);
}
int main(){try{
    auto m=fixture();Record record{};require(eligible(m,base,manager,request_address,record),"valid original request rejected");require(record.actor==actor,"actor mismatch");
    for(Address field:{base+0x6c2d9f0,world+0x30,actors+0x58,user+0xd8,actor,actor+0x68,table+21*8,component,component+0x18,manager,manager+0x18}){
        auto broken=fixture();broken.put(field,Address(0));require(!eligible(broken,base,manager,request_address,record),"broken association accepted");
    }
    m=fixture();m.put(actor+0x60,std::uint32_t(99));require(!eligible(m,base,manager,request_address,record),"wrong actor key accepted");
    m=fixture();m.put(request_address+0x10,std::uint8_t(9));require(!eligible(m,base,manager,request_address,record),"wrong stage type accepted");
    m=fixture();m.put(request_address+0x11,std::uint8_t(3));require(!eligible(m,base,manager,request_address,record),"wrong definition category accepted");
    {   // A non-empty original binding table must be captured while its caller
        // owns it; address-only logging cannot reconstruct it after return.
        FakeMemory memory;Record binding{};Address header=0xa0000,vector=0xb0000;
        std::array<std::uint8_t,16> raw{};std::uint32_t count=2,capacity=2;
        std::memcpy(raw.data(),&vector,8);std::memcpy(raw.data()+8,&count,4);std::memcpy(raw.data()+12,&capacity,4);
        std::array<std::uint8_t,24> data{};for(unsigned i=0;i<data.size();++i)data[i]=std::uint8_t(i+1);
        memory.put(header,raw);memory.put(vector,data);
        require(read_bindings(memory,header,binding)&&binding.bindings_read&&binding.binding_count==2,"binding table capture failed");
        require(std::memcmp(data.data(),binding.binding_records.data(),data.size())==0,"binding payload differs");
        Record empty{};require(read_bindings(memory,0,empty)&&empty.bindings_read&&empty.binding_count==0,"null binding table rejected");
        memory.put(header+8,std::uint32_t(9));Record excessive{};require(!read_bindings(memory,header,excessive),"oversized binding table accepted");
        memory.put(header+8,std::uint32_t(2));memory.put(header+12,std::uint32_t(1));require(!read_bindings(memory,header,excessive),"invalid binding capacity accepted");
        memory.put(header+12,std::uint32_t(2));memory.bytes.erase(vector+23);require(!read_bindings(memory,header,excessive),"partial binding table accepted");
    }
    Records<8> queue;std::vector<std::thread> threads;
    for(unsigned n=0;n<20;++n)threads.emplace_back([&,n]{auto i=queue.reserve();if(i!=Records<8>::unavailable){queue.writable(i).serial=n+1;queue.publish(i);}});
    for(auto& t:threads)t.join();for(unsigned i=0;i<8;++i){auto r=queue.ready(i);require(r&&r->serial,"record not published");queue.consumed(i);require(!queue.ready(i),"record read twice");}
    require(queue.reserve()==Records<8>::unavailable,"record budget not enforced");
    Request request{};std::uint32_t output{};const auto current=GetCurrentThreadId();Submit volatile invoke=&target;
    auto made=safetyhook::InlineHook::create(&target,&replacement,safetyhook::InlineHook::StartDisabled);require(bool(made),"hook construction failed");
    auto hook=std::move(*made);original=hook.original<Submit>();require(bool(hook.enable()),"hook enable failed");
    const Address a=0x99887766,b=reinterpret_cast<Address>(&output),c=reinterpret_cast<Address>(&request),d=0x11223344;
    require(invoke(a,b,c,d)==b&&calls==1&&thread==current,"observer changed return/call count/thread");
    require(got[0]==a&&got[1]==b&&got[2]==c&&got[3]==d,"observer changed arguments");
    require(output==0x12345678&&observed.result_read&&observed.result_code==output,"original result not preserved");
    require(request[0x50]==0x19&&observed.after_read&&observed.after==request,"original request update not preserved");
    require(bool(hook.disable()),"fixture restore failed");require(invoke(a,b,c,d)==b&&calls==2,"restored function failed");
    std::cout<<"PASS: actor/type rejection, bounded concurrent publication, real inline hook preserves four arguments, caller thread, request updates and return; original called exactly once.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
