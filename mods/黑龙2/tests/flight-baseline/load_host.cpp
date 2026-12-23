#include <windows.h>
#include <cstdio>
#include <cstdlib>
int wmain(int argc,wchar_t**argv) {
    if(argc!=3)return 2;
    const unsigned expected=wcstoul(argv[2],nullptr,10);
    HMODULE dll=LoadLibraryW(argv[1]);if(!dll){printf("LoadLibrary failed %lu\n",GetLastError());return 3;}
    using Getter=unsigned(*)();auto status=reinterpret_cast<Getter>(GetProcAddress(dll,"HeiLong2InitializationStatus"));
    auto applied=reinterpret_cast<Getter>(GetProcAddress(dll,"HeiLong2AppliedFeatures"));if(!status||!applied)return 4;
    unsigned value=0;
    for(unsigned i=0;i<200;++i){value=status();if(value!=0&&value!=1)break;Sleep(25);}
    const unsigned bits=applied();printf("status=%u applied=%u expected=%u\n",value,bits,expected);
    Sleep(100);FreeLibrary(dll);return value==expected&&bits==0?0:1;
}
