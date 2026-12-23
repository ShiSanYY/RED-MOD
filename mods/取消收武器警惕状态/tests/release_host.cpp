#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <cstring>
int wmain(int argc,wchar_t** argv){
    if(argc!=2)return 10;
    auto module=LoadLibraryW(argv[1]);
    if(!module){std::printf("LoadLibrary failed: %lu\n",GetLastError());return 11;}
    auto status=reinterpret_cast<unsigned(*)()>(GetProcAddress(module,"SheathedAlertStatus"));
    auto licenses=reinterpret_cast<const char*(*)()>(GetProcAddress(module,"SheathedAlertLicenses"));
    if(!status||!licenses)return 12;
    if(!std::strstr(licenses(),"Boost Software License")||!std::strstr(licenses(),"Permission is hereby granted"))return 13;
    for(unsigned i=0;i<500;++i){
        const auto value=status();
        if(value==2){std::puts("PASS: unsupported host refused; status=2; embedded licenses present");return 0;}
        if(value==3||value==4){std::printf("Unexpected status=%u\n",value);return 14;}
        Sleep(10);
    }
    std::puts("Initialization timed out");return 15;
}
