#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
int wmain(int argc,wchar_t** argv){
    if(argc!=3)return 10;
    const auto module=LoadLibraryW(argv[1]);if(!module){std::printf("load_error=%lu\n",GetLastError());return 11;}
    using Status=DWORD(*)();const auto status=reinterpret_cast<Status>(GetProcAddress(module,"CrimsonMeditationInitializationResult"));
    if(!status)return 12;
    for(unsigned i=0;i<400;++i){
        const auto value=status();
        if(value!=0xffffffffu){std::printf("initialization_result=%lu\n",value);return value==wcstoul(argv[2],nullptr,10)?0:13;}
        Sleep(25);
    }
    return 14;
}
