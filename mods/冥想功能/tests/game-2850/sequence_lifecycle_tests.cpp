#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <iostream>
#include <map>
#include <stdexcept>
#include "safetyhook.hpp"
#include "sequence_lifecycle_observer.hpp"
using namespace meditation::sequence_lifecycle;
void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
struct FakeMemory {
    std::map<Address,std::uint8_t> bytes;
    template<class T> void put(Address at,const T& value){auto p=reinterpret_cast<const std::uint8_t*>(&value);for(std::size_t i=0;i<sizeof(value);++i)bytes[at+i]=p[i];}
    bool read(Address at,void* out,std::size_t n) noexcept {
        for(std::size_t i=0;i<n;++i)if(!bytes.contains(at+i))return false;
        for(std::size_t i=0;i<n;++i)static_cast<std::uint8_t*>(out)[i]=bytes[at+i];return true;
    }
};
constexpr Address base=0x140000000,world=0x20000,actors=0x30000,user=0x40000,actor=0x50000,
    table=0x60000,component=0x70000,manager=0x80000,root=0x90000,system_object=0xa0000,
    stage_object=0xb0000,definition=0xc0000,chars=0xd0000,callback=stage_object+0x290;
FakeMemory fixture(){
    FakeMemory m;m.put(base+0x6c2d9f0,world);m.put(world+0x30,actors);m.put(actors+0x58,user);m.put(user+0xd8,actor);
    m.put(actor,base+0x54778f8);m.put(actor+0x68,table);m.put(table+21*8,component);m.put(component,base+0x54b4ec8);
    m.put(component+0x18,manager);m.put(manager,base+0x54ba6f0);m.put(manager+0x18,actor);
    m.put(base+0x6c2da40,root);m.put(root+0x120,system_object);m.put(system_object,base+0x5b67208);
    m.put(callback,base+0x547c770);m.put(stage_object,base+0x547c538);m.put(stage_object+0x28,manager);
    m.put(stage_object+0x15,std::uint8_t(0));m.put(stage_object+0x60,std::uint8_t(8));m.put(stage_object+0x61,std::uint8_t(4));
    m.put(stage_object+0x48,definition);m.put(definition+0x1b8,chars);
    std::array<char,48> name{};std::strcpy(name.data(),"cd_seq_skill_learned_sword");m.put(chars,name);
    m.put(stage_object+0x30,Address(0x17c));m.put(stage_object+0x298,std::uint32_t(282));
    m.put(stage_object+0x28b,std::uint8_t(0));m.put(stage_object+0x441,std::uint8_t(1));return m;
}
Tick next_tick{};End next_end{};unsigned tick_calls{},end_calls{},post_tick{},post_end{};DWORD got_thread{};
Address got_system{},got_args[4]{};float got_delta[2]{};
__attribute__((noinline)) void tick_target(Address s,float a,float b){
    ++tick_calls;got_thread=GetCurrentThreadId();got_system=s;got_delta[0]=a;got_delta[1]=b;
}
__attribute__((noinline)) void tick_replacement(Address s,float a,float b){
    next_tick(s,a,b);post_tick=tick_calls;
}
__attribute__((noinline)) Address end_target(Address a,Address b,Address c,Address d){
    ++end_calls;got_thread=GetCurrentThreadId();got_args[0]=a;got_args[1]=b;got_args[2]=c;got_args[3]=d;return a^b^c^d;
}
__attribute__((noinline)) Address end_replacement(Address a,Address b,Address c,Address d){
    auto r=next_end(a,b,c,d);post_end=end_calls;return r;
}
int main(){try{
    auto m=fixture();Record record{};require(current(m,base,record)&&record.system==system_object,"current context rejected");
    require(stage(m,base,callback,record)&&record.sequence_id==282&&record.stage_key==0x17c,"valid stage rejected");
    for(Address at:{base+0x6c2d9f0,user+0xd8,actor,component,manager+0x18,root+0x120,system_object,callback,stage_object,stage_object+0x28,stage_object+0x48}){
        m=fixture();m.put(at,Address(0));Record bad{};require(!stage(m,base,callback,bad),"foreign/broken context accepted");
    }
    for(Address at:{stage_object+0x15,stage_object+0x60,stage_object+0x61}){
        m=fixture();m.put(at,std::uint8_t(9));Record bad{};require(!stage(m,base,callback,bad),"wrong stage type accepted");
    }
    m=fixture();m.put(chars,'X');require(!stage(m,base,callback,record),"wrong name accepted");
    m=fixture();std::array<char,48> unended{};unended.fill('a');m.put(chars,unended);require(!stage(m,base,callback,record),"unterminated name accepted");
    m=fixture();m.put(stage_object+0x298,std::uint32_t(0xffffffff));require(!stage(m,base,callback,record),"invalid sequence id accepted");
    m=fixture();record={};require(stage(m,base,callback,record),"stage restore failed");m.put(stage_object+0x28b,std::uint8_t(1));after(m,base,record);
    require(record.after_read&&record.before_28b==0&&record.after_28b==1,"callback changes missed");
    for(Address at:{stage_object,stage_object+0x30,stage_object+0x298}){
        m=fixture();record={};require(stage(m,base,callback,record),"stage fixture failed");m.put(at,Address(0));after(m,base,record);
        require(!record.after_read,"reused/destroyed stage accepted");
    }
    meditation::sequence_observer::Records<2,Record> queue;
    for(unsigned n=0;n<2;++n){auto i=queue.reserve();queue.writable(i).sequence_id=n+100;queue.publish(i);require(queue.ready(i)->sequence_id==n+100,"typed queue mismatch");queue.consumed(i);}
    require(queue.reserve()==decltype(queue)::unavailable,"lifetime cap exceeded");
    auto tick=safetyhook::InlineHook::create(&tick_target,&tick_replacement,safetyhook::InlineHook::StartDisabled);
    auto end=safetyhook::InlineHook::create(&end_target,&end_replacement,safetyhook::InlineHook::StartDisabled);
    require(bool(tick)&&bool(end),"fixture hook construction failed");next_tick=tick->original<Tick>();next_end=end->original<End>();
    require(bool(tick->enable())&&bool(end->enable()),"fixture hook enable failed");
    Tick volatile invoke_tick=&tick_target;End volatile invoke_end=&end_target;const auto thread=GetCurrentThreadId();
    invoke_tick(0xabcde,1.25f,-0.125f);
    require(tick_calls==1&&post_tick==1&&got_thread==thread&&got_system==0xabcde&&got_delta[0]==1.25f&&got_delta[1]==-0.125f,"update ABI/order changed");
    require(invoke_end(0xabc,0xdef,0x123,0x456)==(0xabc^0xdef^0x123^0x456)&&end_calls==1&&post_end==1&&got_thread==thread,"callback return/order changed");
    require(got_args[0]==0xabc&&got_args[1]==0xdef&&got_args[2]==0x123&&got_args[3]==0x456,"callback arguments changed");
    require(bool(end->disable())&&bool(tick->disable()),"fixture restore failed");invoke_tick(77,2.f,3.f);require(tick_calls==2&&post_tick==1,"restored fixture failed");
    std::cout<<"PASS: fresh context/stage rejection, destroyed/reused stage rejection, lifetime record cap, real hooks preserve float ABI, callback arguments/return, thread and exact call count.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}return 0;}
