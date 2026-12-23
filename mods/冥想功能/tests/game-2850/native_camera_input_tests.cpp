#include "native_camera_input.hpp"
#include <iostream>
#include <stdexcept>
#include <unordered_map>
#include <cstring>
void check(bool b){if(!b)throw std::runtime_error("camera scope check failed");}
using Address=std::uintptr_t;
struct Memory {
    std::unordered_map<Address,Address> values;
    bool read(Address at,void* out,std::size_t size){auto it=values.find(at);if(it==values.end())return false;std::memcpy(out,&it->second,size);return true;}
};
int main(){
    constexpr Address base=0x140000000,registry=0x10000,manager=0x11000,entity=0x12000,array=0x13000,component=0x14000,script=0x15000;
    Memory m{{{base+0x6c2d9e0,registry},{registry,manager},{manager,base+0x54bb398},{manager+0x40,entity+0x28},{entity+0x210,array},{entity+0x218,1},{array,component},{component,base+0x54fc8c8},{component+0x10,entity},{component+0x340,script},{script,base+0x55f3770}}};
    check(meditation::camera_input::current_script(m,base,script));
    check(!meditation::camera_input::current_script(m,base,script+8));
    auto bad=m;bad.values[component+0x10]=entity+8;check(!meditation::camera_input::current_script(bad,base,script));
    bad=m;bad.values[entity+0x218]=25;check(!meditation::camera_input::current_script(bad,base,script));
    bad=m;bad.values[script]=base+0x99;check(!meditation::camera_input::current_script(bad,base,script));
    unsigned calls{};std::uint8_t flag=1;
    auto run=[&]{++calls;return flag;};
    check(meditation::camera_input::forward(false,flag,run)==1&&flag==1&&calls==1);
    check(meditation::camera_input::forward(true,flag,run)==0&&flag==1&&calls==2);
    flag=0;check(meditation::camera_input::forward(true,flag,run)==0&&flag==0);
    flag=2;check(meditation::camera_input::forward(true,flag,run)==2&&flag==2);
    flag=1;try{meditation::camera_input::forward(true,flag,[&]()->int{check(flag==0);throw 7;});}catch(int){}check(flag==1);
    std::cout<<"PASS active camera/type/owner/count scope, foreign rejection, original once, temporary input override and restoration including exception\n";
}
