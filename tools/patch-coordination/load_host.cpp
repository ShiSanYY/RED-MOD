#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <cwchar>
int wmain(int argc,wchar_t** argv){
 if(argc!=4)return 10;
 HMODULE dll=LoadLibraryW(argv[1]);if(!dll)return 11;
 char symbol[100]{};WideCharToMultiByte(CP_UTF8,0,argv[2],-1,symbol,100,nullptr,nullptr);
 auto status=(unsigned(*)())GetProcAddress(dll,symbol);if(!status)return 12;
 auto expected=std::wcstoul(argv[3],nullptr,10);
 for(int i=0;i<400;++i){auto value=status();if(value==expected){std::printf("PASS %s=%u\n",symbol,value);return 0;}Sleep(25);}
 std::printf("FAIL %s=%u expected=%lu\n",symbol,status(),expected);return 13;
}
