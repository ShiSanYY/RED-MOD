#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cwchar>
#include <cstdio>
int wmain(int argc,wchar_t** argv){
 if(argc!=4)return 10;
 auto module=LoadLibraryW(argv[1]);if(!module)return 11;
 using Status=DWORD(WINAPI*)();using Command=DWORD(WINAPI*)(void*);
 auto result=reinterpret_cast<Status>(GetProcAddress(module,"CrimsonSurvivalInitializationResult"));
 if(!result)return 12;
 for(unsigned i=0;i<400;++i){auto value=result();if(value!=0xffffffffu){
  if(value!=wcstoul(argv[2],nullptr,10))return 13;
  auto resources=reinterpret_cast<Command>(GetProcAddress(module,"SurvivalStartResources"));
  auto flags=reinterpret_cast<Command>(GetProcAddress(module,"SurvivalResourcesFlags"));
  if(!resources||!flags)return 15;
  if(resources(nullptr)!=3)return 16;
  if(flags(nullptr)!=wcstoul(argv[3],nullptr,10))return 17;
  std::printf("automatic_initialization=%lu config_flags=%lu; no gameplay initialized\n",value,flags(nullptr));return 0;
 }Sleep(25);}
 return 14;
}
