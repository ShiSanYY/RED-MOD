#include "observer_host.hpp"
#include "scaled_clock.hpp"
#include <atomic>
#include <cstdio>
#include <cstdlib>
using Address=std::uintptr_t;
using meditation::observer_host::Memory;
Address image_base{};bool fixture_seated{};bool physical_escape{};
#define SEQUENCE_WORLD_TIME
#define SPEED_FIXTURE
#include "sequence_speed.inl"
void check(bool v){if(!v){std::puts("configured input failed");std::exit(1);}}
SHORT WINAPI key_mock(int key){SetLastError(23);return key==VK_ESCAPE?(physical_escape?SHORT(0x8000):0):SHORT(0x8000);}
UINT WINAPI raw_mock(HRAWINPUT,UINT,LPVOID data,PUINT,UINT){SetLastError(23);return data?sizeof(RAWINPUT):0;}
BOOL WINAPI peek_mock(LPMSG,HWND,UINT,UINT,UINT){SetLastError(23);return TRUE;}
int main(){
    real_key=key_mock;real_raw=raw_mock;real_peek=peek_mock;speed_enabled.store(true);
    meditation::controls::accelerate_key='E';fixture_seated=true;
    check(speed_key('E')==0&&GetLastError()==23);check(speed_key(VK_SPACE)==SHORT(0x8000));
    RAWINPUT raw{};raw.header.dwType=RIM_TYPEKEYBOARD;raw.data.keyboard.VKey='E';raw.data.keyboard.MakeCode=0x12;UINT size=sizeof(raw);
    speed_raw(nullptr,RID_INPUT,&raw,&size,sizeof(RAWINPUTHEADER));check(raw.data.keyboard.VKey==255&&raw.data.keyboard.MakeCode==0&&GetLastError()==23);
    MSG msg{};msg.message=WM_KEYDOWN;msg.wParam='E';speed_peek(&msg,nullptr,0,0,PM_REMOVE);check(msg.message==WM_NULL);
    msg={};msg.message=WM_CHAR;msg.wParam='e';msg.lParam=LPARAM(MapVirtualKeyW('E',MAPVK_VK_TO_VSC))<<16;
    speed_peek(&msg,nullptr,0,0,PM_REMOVE);check(msg.message==WM_NULL&&GetLastError()==23);
    fixture_seated=false;check(speed_key('E')==SHORT(0x8000));
    physical_escape=true;check(speed_key(VK_ESCAPE)==SHORT(0x8000));
    for(bool seated:{false,true})for(bool enabled:{false,true}){
        fixture_seated=seated;speed_enabled.store(enabled);
        check(speed_key(VK_ESCAPE)==SHORT(0x8000)&&GetLastError()==23);
        raw.data.keyboard.VKey=VK_ESCAPE;raw.data.keyboard.MakeCode=1;
        speed_raw(nullptr,RID_INPUT,&raw,&size,sizeof(RAWINPUTHEADER));
        check(raw.data.keyboard.VKey==VK_ESCAPE&&raw.data.keyboard.MakeCode==1);
        for(UINT kind:{WM_KEYDOWN,WM_KEYUP,WM_CHAR}){
            msg={};msg.message=kind;msg.wParam=VK_ESCAPE;
            speed_peek(&msg,nullptr,0,0,PM_REMOVE);check(msg.message==kind&&msg.wParam==VK_ESCAPE);
        }
    }
    check(speed_key('W')==SHORT(0x8000));
    std::puts("PASS configured acceleration, original Space released, character mapping, Esc unchanged across key/raw/message routes and seated/disabled states");
}
