#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <iostream>
int wmain(int argc,wchar_t** argv) {
    if(argc!=2)return 1;
    HMODULE dll=LoadLibraryW(argv[1]);if(!dll){std::cerr<<GetLastError();return 2;}
    using Getter=unsigned(*)();auto status=reinterpret_cast<Getter>(GetProcAddress(dll,"BackBowVisibilityStatus"));
    if(!status)return 3;
    for(unsigned i=0;i<100&&status()<2;++i)Sleep(20);
    if(status()!=2)return 4;
    std::cout<<"PASS ASI rejects ordinary host before hooks or writes\n";
    FreeLibrary(dll);return 0;
}
