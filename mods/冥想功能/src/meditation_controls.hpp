#pragma once
#include <atomic>
#include <cstdint>
#include <optional>
#include <string_view>

namespace meditation::controls {
inline int enter_key=0x76;
inline int accelerate_key=0x20;
inline bool direction(unsigned key) {
    return key=='W'||key=='A'||key=='S'||key=='D'||(key>=0x25&&key<=0x28);
}
inline bool keyboard_key(unsigned key) {
    // Mouse buttons, Escape, modifiers/system shortcuts and movement keys
    // cannot safely serve as these two actions. Use an unused keyboard key.
    if(key<8||key>0xfe||key==0x1b||direction(key))return false;
    if((key>=0x10&&key<=0x12)||(key>=0x5b&&key<=0x5f)||(key>=0xa0&&key<=0xa5))return false;
    return key==8||key==9||key==0xc||key==0xd||key==0x13||key==0x14||key==0x20
        ||key==0x21||key==0x22||key==0x23||key==0x24||(key>=0x2c&&key<=0x2f)
        ||(key>=0x30&&key<=0x39)||(key>=0x41&&key<=0x5a)||(key>=0x60&&key<=0x87)
        ||key==0x90||key==0x91||(key>=0xba&&key<=0xc0)||(key>=0xdb&&key<=0xdf)||key==0xe2;
}
inline std::optional<unsigned> parse_vk(std::wstring_view value) {
    const auto comment=value.find_first_of(L";#");
    if(comment!=value.npos)value=value.substr(0,comment);
    while(!value.empty()&&(value.front()==L' '||value.front()==L'\t'))value.remove_prefix(1);
    while(!value.empty()&&(value.back()==L' '||value.back()==L'\t'||value.back()==L'\r'||value.back()==L'\n'))value.remove_suffix(1);
    unsigned radix=10,number=0;
    if(value.size()>2&&value[0]==L'0'&&(value[1]==L'x'||value[1]==L'X')){radix=16;value.remove_prefix(2);}
    if(value.empty()||value.size()>8)return {};
    for(auto ch:value){
        const unsigned digit=ch>=L'0'&&ch<=L'9'?unsigned(ch-L'0'):ch>=L'a'&&ch<=L'f'?unsigned(ch-L'a'+10):ch>=L'A'&&ch<=L'F'?unsigned(ch-L'A'+10):99;
        if(digit>=radix||number>(254-digit)/radix)return {};
        number=number*radix+digit;
    }
    return keyboard_key(number)?std::optional<unsigned>(number):std::nullopt;
}
struct BindingResult {int enter{0x76},accelerate{0x20};bool valid{true};};
inline BindingResult bindings(std::wstring_view enter,std::wstring_view accelerate) {
    auto e=parse_vk(enter),a=parse_vk(accelerate);
    if(!e||!a||*e==*a)return {0x76,0x20,false};
    return {int(*e),int(*a),true};
}
} // namespace meditation::controls
