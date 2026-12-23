#define NOMINMAX
#include "runtime_config.hpp"
#include <cstdio>
#include <cstdlib>
void check(bool value){if(!value)std::abort();}
int wmain(int argc,wchar_t** argv){
 check(argc==2);const wchar_t* path=argv[1];DeleteFileW(path);check(survival::config_file(path)==63);
 const wchar_t* names[]={L"InfiniteHealth",L"InfiniteStamina",L"InfiniteSpirit",L"ZeroNecklaceCooldown",L"DrowningProtection",L"InstantDeathProtection"};
 for(unsigned mask=0;mask<64;++mask){
  for(unsigned i=0;i<6;++i)check(WritePrivateProfileStringW(L"Features",names[i],mask&(1u<<i)?L"1":L"0",path));
  check(survival::config_file(path)==mask);
 }
 check(DeleteFileW(path));std::puts("All 64 independent configuration combinations and default-enabled behavior passed.");
}
