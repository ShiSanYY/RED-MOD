#include "meditation_controls.hpp"
#include <cstdio>
#include <cstdlib>
void check(bool v){if(!v){std::puts("controls test failed");std::exit(1);}}
int main(){
    using namespace meditation::controls;
    check(parse_vk(L"0x76")==118);check(parse_vk(L"118")==118);check(parse_vk(L" 0X20 ; Space")==32);
    check(parse_vk(L"69")==0x45);check(parse_vk(L"0x78")==120);
    for(auto s:{L"",L"F7",L"Space",L"-1",L"0x100",L"99999999",L"0x",L"1",L"0x1B",L"0x57",L"0x26",L"0x10",L"0x5B",L"0x76junk"})check(!parse_vk(s));
    auto b=bindings(L"119",L"0x45");check(b.valid&&b.enter==119&&b.accelerate==69);
    b=bindings(L"0x77",L"119");check(!b.valid&&b.enter==118&&b.accelerate==32);
    b=bindings(L"garbage",L"0x45");check(!b.valid&&b.enter==118&&b.accelerate==32);
    std::puts("PASS decimal/hex keyboard codes, reserved/conflicting fallback");
}
