#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
int wmain(int argc,wchar_t** argv){
 if(argc!=3)return 10;
 auto module=LoadLibraryW(argv[1]);if(!module)return 11;
 char name[128]{};if(!WideCharToMultiByte(CP_UTF8,0,argv[2],-1,name,128,nullptr,nullptr))return 12;
 auto status=reinterpret_cast<unsigned(*)()>(GetProcAddress(module,name));if(!status)return 13;
 for(unsigned i=0;i<1000;++i){auto value=status();if(value==2){std::puts("PASS: unsupported host rejected");return 0;}if(value==3||value==4)return 14;Sleep(10);}
 return 15;
}
