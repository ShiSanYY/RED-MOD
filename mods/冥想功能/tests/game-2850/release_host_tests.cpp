#include "release_host.hpp"
#include <iostream>
#include <stdexcept>
void check(bool value){if(!value)throw std::runtime_error("release host check failed");}
int main(int argc,char** argv){
    check(argc==2);
    const std::wstring config=std::wstring(argv[1],argv[1]+std::strlen(argv[1]))+L"\\absent.ini";
    check(meditation::release::option(config,L"Enabled"));
    check(meditation::release::option(config,L"EnableEquipment"));
    check(meditation::release::option(config,L"EnableLantern"));
    check(meditation::release::option(config,L"EnableSpeed"));
    check(meditation::release::option(config,L"EnableWeather"));
    check(meditation::release::option(config,L"EnableNPCSpeed"));
    check(meditation::release::option(config,L"EnableEnvironmentSpeed"));
    meditation::release::log_bytes=meditation::release::log_limit-10;
    check(meditation::release::reserve_log(10));
    check(!meditation::release::reserve_log(1));
    SetEnvironmentVariableW(L"LOCALAPPDATA",nullptr);
    check(meditation::release::open_log()==INVALID_HANDLE_VALUE);
    SetEnvironmentVariableW(L"LOCALAPPDATA",L"relative");
    check(meditation::release::open_log()==INVALID_HANDLE_VALUE);
    std::cout<<"PASS missing INI enables accepted features, bounded logging, no relative/game-folder fallback\n";
}
