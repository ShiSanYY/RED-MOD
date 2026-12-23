#include "observer_host.hpp"
#include <atomic>
#include <iostream>
#include <stdexcept>
using Address=std::uintptr_t;
using meditation::observer_host::Memory;
Address image_base{};bool fixture_seated{};
#define SPEED_FIXTURE
#define SEQUENCE_WORLD_TIME
#define SEQUENCE_INPUT_CHAIN
#include "sequence_speed.inl"
void check(bool value){if(!value)throw std::runtime_error("input callback chain check failed");}
unsigned raw_calls{},key_calls{},retains{},releases{};
UINT WINAPI route_raw(HRAWINPUT,UINT,LPVOID data,PUINT,UINT){++raw_calls;SetLastError(123);return data?sizeof(RAWINPUT):0;}
SHORT WINAPI route_key(int){++key_calls;SetLastError(124);return SHORT(0x8001);}
bool retain_mock(Address at,HMODULE* out){
    if(at!=Address(&route_raw)&&at!=Address(&route_key))return false;
    *out=reinterpret_cast<HMODULE>(Address(1));++retains;return true;
}
void release_mock(HMODULE m){check(m==reinterpret_cast<HMODULE>(Address(1)));++releases;}
int main(){
    check(sibling_input_chain_path(L"D:\\Games\\Crimson Desert\\bin64\\CrimsonRoute.asi",L"D:\\Games\\Crimson Desert\\bin64\\CrimsonDesert.exe"));
    check(!sibling_input_chain_path(L"D:\\Elsewhere\\CrimsonRoute.asi",L"D:\\Games\\Crimson Desert\\bin64\\CrimsonDesert.exe"));
    check(!sibling_input_chain_path(L"D:\\Games\\Crimson Desert\\bin64\\CrimsonRoute.asi.dll",L"D:\\Games\\Crimson Desert\\bin64\\CrimsonDesert.exe"));
    check(supported_input_chain_path(L"e:\\steam\\steamapps\\common\\crimson desert\\bin64\\crimsonroute.asi"));
    check(!supported_input_chain_path(L"E:\\CrimsonRoute.asi"));
    check(!supported_input_chain_path(L"E:\\Steam\\steamapps\\common\\Crimson Desert\\bin64\\CrimsonRoute.asi.dll"));
    HMODULE rejected{};check(!retain_input_chain(Address(&route_key),&rejected)&&!rejected); // Actual executable is not allowlisted.
    input_chain_retain=&retain_mock;input_chain_release=&release_mock;
    auto* region=VirtualAlloc(nullptr,0x50df000,MEM_RESERVE,PAGE_READWRITE);check(region);image_base=Address(region);
    check(VirtualAlloc(reinterpret_cast<void*>(image_base+0x50de000),4096,MEM_COMMIT,PAGE_READWRITE));
    auto slot=[](Address rva)->void*&{return *reinterpret_cast<void**>(image_base+rva);};
    slot(0x50de6a8)=reinterpret_cast<void*>(&route_raw);slot(0x50de728)=reinterpret_cast<void*>(&route_key);slot(0x50de930)=nullptr;
    const auto original_raw=real_raw;const auto original_key=real_key;
    check(!speed_install()&&retains==2&&releases==2&&real_raw==original_raw&&real_key==original_key);
    check(slot(0x50de6a8)==reinterpret_cast<void*>(&route_raw)&&slot(0x50de728)==reinterpret_cast<void*>(&route_key));
    slot(0x50de930)=reinterpret_cast<void*>(real_peek);check(speed_install());
    check(real_raw==&route_raw&&real_key==&route_key&&retains==4&&releases==2);
    speed_enabled=true;fixture_seated=true;
    RAWINPUT raw{};raw.header.dwType=RIM_TYPEKEYBOARD;raw.data.keyboard.VKey=VK_SPACE;UINT size=sizeof(raw);
    check(speed_raw(nullptr,RID_INPUT,&raw,&size,sizeof(RAWINPUTHEADER))==sizeof(raw));
    check(raw.data.keyboard.VKey==255&&raw_calls==1&&GetLastError()==123);
    check(speed_key(VK_SPACE)==0&&key_calls==1&&GetLastError()==124);
    check(speed_key('W')==SHORT(0x8001)&&key_calls==2);fixture_seated=false;
    check(speed_key(VK_SPACE)==SHORT(0x8001)&&key_calls==3);
    check(!speed_install()&&retains==4);VirtualFree(region,0,MEM_RELEASE);
    std::cout<<"PASS exact module scope, retained callback lifetime, no writes on unknown callback, prior input forwarded once with errors preserved, seated-only Space control, direction and standing preserved, repeated install refusal\n";
}
