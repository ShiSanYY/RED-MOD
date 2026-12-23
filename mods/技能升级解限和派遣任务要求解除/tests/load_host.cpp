#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <iostream>
int wmain(int argc,wchar_t** argv){
 if(argc!=2)return 1;auto h=LoadLibraryW(argv[1]);if(!h)return 2;
 auto status=reinterpret_cast<unsigned(*)()>(GetProcAddress(h,"JiNengStatus"));if(!status)return 3;
 for(unsigned i=0;i<100&&status()!=3;++i)Sleep(20);
 if(status()!=3)return 4;
 std::cout<<"PASS: non-game host rejected without patches\n";
 // Process exit handles unload after asynchronous initialization has finished.
 return 0;
}
