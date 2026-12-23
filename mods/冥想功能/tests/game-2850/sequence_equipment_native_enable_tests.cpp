#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <array>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using Address=std::uintptr_t;
Address component_address{},scene_address{};
unsigned enabled_calls{},disabled_calls{},scene_calls{};
void check(bool b){if(!b)throw std::runtime_error("native renderer toggle fixture failed");}
void on(Address c){check(c==component_address);++enabled_calls;}
void off(Address c){check(c==component_address);++disabled_calls;}
void scene_changed(Address s,unsigned change,bool refresh){check(s==scene_address&&change==2&&refresh);++scene_calls;}
template<class T,class A>void put(A& bytes,std::size_t at,T value){std::memcpy(bytes.data()+at,&value,sizeof(value));}
int main(int argc,char** argv){
    if(argc!=2)return 2;
    std::ifstream input(argv[1],std::ios::binary);std::vector<char> code{std::istreambuf_iterator<char>(input),{}};
    check(code.size()==0x121);
    void* executable=VirtualAlloc(nullptr,code.size(),MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);check(executable);
    std::memcpy(executable,code.data(),code.size());DWORD previous{};
    check(VirtualProtect(executable,code.size(),PAGE_EXECUTE_READ,&previous));FlushInstructionCache(GetCurrentProcess(),executable,code.size());
    alignas(16) std::array<unsigned char,0x100> component{},weak{};
    alignas(16) std::array<unsigned char,0x200> scene{};
    std::array<Address,128> cvt{},svt{};
    component_address=reinterpret_cast<Address>(component.data());scene_address=reinterpret_cast<Address>(scene.data());
    cvt[0x2e8/8]=reinterpret_cast<Address>(&on);cvt[0x2f0/8]=reinterpret_cast<Address>(&off);
    svt[0x2e8/8]=reinterpret_cast<Address>(&scene_changed);
    put(component,0,reinterpret_cast<Address>(cvt.data()));put(component,0x60,reinterpret_cast<Address>(weak.data()));
    put(weak,8,scene_address+0x28);put(scene,0,reinterpret_cast<Address>(svt.data()));
    component[0x58]=1;scene[0xfd]=0x18;
    using Setter=void(*)(Address,const std::uint8_t*);auto setter=reinterpret_cast<Setter>(executable);
    const auto before=component;std::uint8_t value{};
    setter(component_address,&value);check(disabled_calls==1&&enabled_calls==0&&scene_calls==1&&component[0x58]==0);
    for(std::size_t i=0;i<component.size();++i)check(component[i]==(i==0x58?0:before[i]));
    setter(component_address,&value);check(disabled_calls==1&&scene_calls==1);
    value=1;setter(component_address,&value);check(enabled_calls==1&&scene_calls==2&&component==before);
    for(unsigned i=0;i<1000;++i){value=0;setter(component_address,&value);value=1;setter(component_address,&value);}
    check(enabled_calls==1001&&disabled_calls==1001&&scene_calls==2002&&component==before);
    // A scene already inactive updates the saved enabled byte without an active-render callback.
    scene[0xfd]=0;value=0;setter(component_address,&value);check(component[0x58]==0&&disabled_calls==1001&&scene_calls==2002);
    VirtualFree(executable,0,MEM_RELEASE);
    std::cout<<"PASS pinned native 3F6360 in private memory: exact component/scene callback arguments, 1001 disable/restore cycles, unchanged same-value calls and inactive-scene behavior; no game process accessed\n";
}
