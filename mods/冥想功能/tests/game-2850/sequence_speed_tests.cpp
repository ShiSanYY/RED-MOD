#include "observer_host.hpp"
#include "scaled_clock.hpp"
#include <atomic>
#include <iostream>
#include <stdexcept>
using Address=std::uintptr_t;
using meditation::observer_host::Memory;
Address image_base{};bool fixture_seated{};
#define SPEED_FIXTURE
#include "sequence_speed.inl"
void check(bool b){if(!b)throw std::runtime_error("speed adapter check failed");}
std::int64_t fixture_time=100;unsigned counter_calls{},raw_calls{},peek_calls{},key_calls{};
BOOL WINAPI counter_mock(LARGE_INTEGER* p){++counter_calls;check(GetLastError()==17);p->QuadPart=fixture_time;SetLastError(23);return TRUE;}
SHORT WINAPI key_mock(int){++key_calls;SetLastError(23);return SHORT(0x8000);}
UINT WINAPI raw_mock(HRAWINPUT,UINT,LPVOID data,PUINT,UINT){++raw_calls;SetLastError(23);return data?sizeof(RAWINPUT):0;}
BOOL WINAPI peek_mock(LPMSG,HWND,UINT,UINT,UINT){++peek_calls;SetLastError(23);return TRUE;}
int main(){
    speed_enabled.store(true);
    real_counter=&counter_mock;real_key=&key_mock;real_raw=&raw_mock;real_peek=&peek_mock;
    LARGE_INTEGER stamp{};SetLastError(17);check(speed_counter(&stamp)&&stamp.QuadPart==100&&GetLastError()==23&&counter_calls==1);
    fixture_seated=true;fixture_time=110;SetLastError(17);speed_counter(&stamp);check(stamp.QuadPart==110);
    fixture_time=120;SetLastError(17);speed_counter(&stamp);check(stamp.QuadPart==160);
    fixture_seated=false;fixture_time=130;SetLastError(17);speed_counter(&stamp);check(stamp.QuadPart==210);
    fixture_time=140;SetLastError(17);speed_counter(&stamp);check(stamp.QuadPart==220);
    RAWINPUT raw{};raw.header.dwType=RIM_TYPEKEYBOARD;raw.data.keyboard.VKey=VK_SPACE;UINT n=sizeof(raw);
    speed_raw(nullptr,RID_INPUT,&raw,&n,sizeof(RAWINPUTHEADER));check(raw.data.keyboard.VKey==VK_SPACE&&GetLastError()==23);
    fixture_seated=true;speed_raw(nullptr,RID_INPUT,&raw,&n,sizeof(RAWINPUTHEADER));check(raw.data.keyboard.VKey==255&&raw_calls==2&&GetLastError()==23);
    raw.data.keyboard.VKey='W';speed_raw(nullptr,RID_INPUT,&raw,&n,sizeof(RAWINPUTHEADER));check(raw.data.keyboard.VKey=='W');
    check(speed_raw(nullptr,RID_INPUT,nullptr,&n,sizeof(RAWINPUTHEADER))==0);
    MSG msg{};msg.message=WM_KEYDOWN;msg.wParam=VK_SPACE;speed_peek(&msg,nullptr,0,0,PM_REMOVE);check(msg.message==WM_NULL&&peek_calls==1&&GetLastError()==23);
    msg.message=WM_KEYDOWN;msg.wParam='W';speed_peek(&msg,nullptr,0,0,PM_REMOVE);check(msg.message==WM_KEYDOWN&&msg.wParam=='W');
    check(speed_key(VK_SPACE)==0&&GetLastError()==23);check(speed_key('W')==SHORT(0x8000));
    fixture_seated=false;check(speed_key(VK_SPACE)==SHORT(0x8000));
    // Exercise actual compare/exchange import installation in private memory.
    auto* region=VirtualAlloc(nullptr,0x50df000,MEM_RESERVE,PAGE_READWRITE);check(region);image_base=Address(region);
    check(VirtualAlloc(reinterpret_cast<void*>(image_base+0x50de000),0x1000,MEM_COMMIT,PAGE_READWRITE));
    auto slot=[](Address rva)->void*&{return *reinterpret_cast<void**>(image_base+rva);};
    slot(0x50de4d0)=reinterpret_cast<void*>(real_counter);slot(0x50de6a8)=reinterpret_cast<void*>(real_raw);
    slot(0x50de728)=reinterpret_cast<void*>(real_key);slot(0x50de930)=reinterpret_cast<void*>(real_peek);
    auto old=slot(0x50de930);slot(0x50de930)=nullptr;check(!speed_install()&&slot(0x50de4d0)==reinterpret_cast<void*>(real_counter));slot(0x50de930)=old;
    check(speed_install());check(slot(0x50de4d0)==reinterpret_cast<void*>(&speed_counter)&&slot(0x50de930)==reinterpret_cast<void*>(&speed_peek));
    check(!speed_install());VirtualFree(region,0,MEM_RELEASE);
    std::cout<<"PASS actual speed wrappers: original calls/errors, continuous timestamps, seated-only Space suppression, directions preserved, null sizing, validated private import installation and refusal\n";
}
