#define MENU_OBSERVER_FIXTURE
#include "menu_return_observer_runtime.cpp"
#include <iostream>
#include <stdexcept>

namespace {
unsigned calls{};Address seen_args[4]{};DWORD seen_thread{},seen_error{};
__attribute__((noinline)) Address target(Address a,Address b,Address c,Address d){
    ++calls;seen_thread=GetCurrentThreadId();seen_error=GetLastError();seen_args[0]=a;seen_args[1]=b;seen_args[2]=c;seen_args[3]=d;SetLastError(6789);return a^b^c^d;
}
void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
}
int main(){try{
    image_base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));
    auto hook=safetyhook::InlineHook::create(&target,&menu,safetyhook::InlineHook::StartDisabled);
    require(bool(hook),"fixture hook failed");original_menu.store(hook->original<Function>());require(bool(hook->enable()),"fixture enable failed");
    Function volatile invoke=&target;const auto thread=GetCurrentThreadId();
    const char name[]="SkillTreePanel",child[]="Kliff";Address b=reinterpret_cast<Address>(name),c=reinterpret_cast<Address>(child);
    SetLastError(1234);auto value=invoke(55,b,c,1);
    require(value==(55^b^c^1)&&calls==1&&seen_error==1234&&GetLastError()==6789,"inactive forward changed original");require(!records.ready(0),"inactive capture");
    expiry.store(GetTickCount64()+120000);serial.store(1);
    SetLastError(1234);value=invoke(77,b,c,0xfeed);
    require(value==(77^b^c^0xfeed)&&calls==2&&seen_thread==thread&&seen_error==1234&&GetLastError()==6789,"active forward changed ABI/count/thread/error");
    require(seen_args[0]==77&&seen_args[1]==b&&seen_args[2]==c&&seen_args[3]==0xfeed,"arguments changed");
    const auto r=records.ready(0);require(r&&r->panel_read&&r->subpanel_read&&r->site==0xcf5360&&r->result==value&&r->serial==1,"capture missing");
    require(std::strcmp(reinterpret_cast<const char*>(r->panel.data()),name)==0&&r->frame_count>0&&r->frame_count<=24&&r->caller,"name/stack absent");
    invoke(1,0,1,4);require(records.ready(1)->panel_read&&!records.ready(1)->subpanel_read&&calls==3,"invalid name affected forward");
    std::array<unsigned char,64> long_name{};long_name.fill('a');Memory mem;std::array<unsigned char,64> output{};
    require(!read_name(mem,reinterpret_cast<Address>(long_name.data()),output),"unterminated input accepted");
    expiry.store(1);invoke(1,b,c,0);require(!records.ready(2)&&calls==4,"expired capture");
    expiry.store(GetTickCount64()+120000);
    for(unsigned i=2;i<capacity;++i)invoke(i,b,c,0);
    require(records.ready(capacity-1)!=nullptr,"capacity not filled");
    const auto before=calls;invoke(1,b,c,0);require(calls==before+1&&records.reserve()==decltype(records)::unavailable,"capacity affected native call");
    // Exercise the second runtime wrapper and nested requests as well.
    original_dispatch.store(&target);require(dispatch(5,b,c,7)==(5^b^c^7),"dispatch return changed");
    require(bool(hook->disable()),"fixture restore failed");
    std::cout<<"PASS: actual menu runtime wrappers preserve four arguments, result, caller thread, exact call count and last error; inactive/expired/invalid strings/capacity pass through; bounded names and stack captured.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}return 0;}
