#define main lifecycle_fixture_main
#include "sequence_lifecycle_tests.cpp"
#undef main
#include "sequence_menu_return.hpp"
#include <thread>

namespace mr=meditation::sequence_menu_return;
namespace {
constexpr Address ui_root=0xe0000,service=0xf0000,menu_event=0x100000,listeners=0x110000,menu_owner=0x120000;
FakeMemory menu_fixture(){
    auto m=fixture();m.put(stage_object+0x442,std::uint8_t(1));
    m.put(base+0x6c2da48,ui_root);m.put(ui_root+0xb0,service);m.put(root+0x28,service);
    m.put(service+0x8d0,menu_event);m.put(menu_event,base+0x549cf60);
    m.put(menu_event+0x40,listeners);m.put(menu_event+0x48,std::uint32_t(1));m.put(menu_event+0x4c,std::uint32_t(1));
    m.put(listeners,menu_owner);m.put(menu_owner,base+0x55562f8);m.put(listeners+8,base+0xcff780);return m;
}
thread_local mr::Scope scoped{};
End event_next{};unsigned event_calls{},cleanup_calls{};Address event_args[4]{};
FakeMemory hooked_memory;
Record hooked_owned{};
Address caller_for_fixture=base+0x8de028c;
std::uint64_t key_for_fixture=0x17c;
__attribute__((noinline)) Address event_target(Address a,Address b,Address c,Address d){++event_calls;event_args[0]=a;event_args[1]=b;event_args[2]=c;event_args[3]=d;return a^b^c^d;}
__attribute__((noinline)) Address event_filter(Address a,Address b,Address c,Address d){
    if(mr::suppress(hooked_memory,base,scoped,key_for_fixture,hooked_owned,caller_for_fixture,a,std::uint8_t(b)))return 0;
    return event_next(a,b,c,d);
}
Address simulate_native_cleanup(bool ours){
    mr::Scope scope{};
    if(ours)mr::make_scope(hooked_memory,base,stage_object,key_for_fixture,hooked_owned,scope);
    mr::ScopeGuard guard(scoped,scope);++cleanup_calls;
    End volatile invoke=&event_target;
    return invoke(menu_event,1,0xcafe,0xbeef);
}
}
int main(){if(lifecycle_fixture_main())return 1;try{
    auto m=menu_fixture();Record owned{};require(stage(m,base,callback,owned,false),"stage fixture failed");
    mr::Scope scope{};require(mr::make_scope(m,base,stage_object,0x17c,owned,scope),"owned scope refused");
    require(mr::suppress(m,base,scope,0x17c,owned,base+0x8de028c,menu_event,1),"owned menu return not selected");
    auto padded=menu_fixture();std::array<char,48> native_name=owned.name;
    const auto name_length=std::strlen(native_name.data());
    for(std::size_t i=name_length+1;i<native_name.size();++i)native_name[i]=char(0x51+i);
    padded.put(chars,native_name);mr::Scope same_name{};
    require(mr::make_scope(padded,base,stage_object,0x17c,owned,same_name),"same resource rejected because of bytes after the name terminator");
    require(mr::suppress(padded,base,same_name,0x17c,owned,base+0x8de028c,menu_event,1),"same resource padding prevented suppression");
    auto unended=owned;unended.name.fill('a');require(!mr::same_name(unended.name,native_name),"unterminated owned name accepted");
    mr::ScopeStatus status{};mr::Scope checked{};
    require(mr::make_scope(padded,base,stage_object,0x17c,owned,checked,&status)&&status==mr::ScopeStatus::accepted,"valid scope reason missing");
    require(!mr::make_scope(padded,base,stage_object,0x17d,owned,checked,&status)&&status==mr::ScopeStatus::stage_not_owned,"wrong-key reason missing");
    for(Address at:{base+0x6c2da48,ui_root+0xb0,root+0x28,service+0x8d0,menu_event,menu_event+0x40,listeners,menu_owner,listeners+8,stage_object+0x30,stage_object+0x28}){
        auto broken=menu_fixture();broken.put(at,Address(0));mr::Scope rejected{};
        require(!mr::make_scope(broken,base,stage_object,0x17c,owned,rejected),"changed event/stage accepted");
        require(!mr::suppress(broken,base,scope,0x17c,owned,base+0x8de028c,menu_event,1),"changed event/stage suppressed");
    }
    for(auto count:{0u,2u}){auto broken=menu_fixture();broken.put(menu_event+0x48,count);Address event{};require(!mr::event_target(broken,base,event),"multiple/absent listeners accepted");}
    for(auto count:{0u,65u}){auto broken=menu_fixture();broken.put(menu_event+0x4c,count);Address event{};require(!mr::event_target(broken,base,event),"invalid listener capacity accepted");}
    auto broken=menu_fixture();broken.put(stage_object+0x442,std::uint8_t(0));mr::Scope refused{};require(!mr::make_scope(broken,base,stage_object,0x17c,owned,refused),"stage without menu return accepted");
    require(!mr::suppress(m,base,scope,0,owned,base+0x8de028c,menu_event,1),"unowned event suppressed");
    require(!mr::suppress(m,base,scope,0x17d,owned,base+0x8de028c,menu_event,1),"wrong key suppressed");
    require(!mr::suppress(m,base,scope,0x17c,owned,base+0x590612,menu_event,0),"start close suppressed");
    require(!mr::suppress(m,base,scope,0x17c,owned,base+0x12345,menu_event,1),"manual/other caller suppressed");
    require(!mr::suppress(m,base,scope,0x17c,owned,base+0x8de028c,menu_event+8,1),"foreign event suppressed");
    auto other=owned;other.name[0]='X';require(!mr::suppress(m,base,scope,0x17c,other,base+0x8de028c,menu_event,1),"wrong animation suppressed");
    {mr::ScopeGuard outer(scoped,scope);require(scoped.event==menu_event,"outer scope absent");
        {mr::ScopeGuard inner(scoped,{});require(!scoped.event,"foreign nested scope inherited ownership");}
        require(scoped.event==menu_event,"outer scope not restored");
        bool isolated=false;std::thread check([&]{isolated=!scoped.event;});check.join();require(isolated,"scope leaked across threads");
    }require(!scoped.event,"scope leaked after cleanup");
    hooked_memory=menu_fixture();hooked_owned=owned;
    auto hook=safetyhook::InlineHook::create(&event_target,&event_filter,safetyhook::InlineHook::StartDisabled);
    require(bool(hook),"event fixture hook failed");event_next=hook->original<End>();require(bool(hook->enable()),"event fixture enable failed");
    require(simulate_native_cleanup(true)==0&&cleanup_calls==1&&event_calls==0,"owned native cleanup/menu filter mismatch");
    const auto result=simulate_native_cleanup(false);
    require(cleanup_calls==2&&event_calls==1&&result==(menu_event^1^0xcafe^0xbeef),"original/native unrelated return changed");
    require(event_args[0]==menu_event&&event_args[1]==1&&event_args[2]==0xcafe&&event_args[3]==0xbeef,"unrelated event args changed");
    caller_for_fixture=base+0x12345;simulate_native_cleanup(true);require(event_calls==2&&cleanup_calls==3,"manual event inside owned cleanup suppressed");
    require(bool(hook->disable()),"event fixture disable failed");
    std::cout<<"PASS: exact owned key/current actor/event/listener/caller only; close/manual/foreign/changed events pass through; cleanup runs; nested and cross-thread scopes isolated; actual event hook return/args preserved.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}return 0;}
