#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cwchar>
const wchar_t* selected_path{};
DWORD TestModuleFileNameW(HMODULE,wchar_t* out,DWORD size){auto n=std::wcslen(selected_path);if(n>=size)return 0;std::wcscpy(out,selected_path);return DWORD(n);}
#define GetModuleFileNameW TestModuleFileNameW
#include "E:/RED MOD/mods/技能升级解限和派遣任务要求解除/src/game-2949/runtime.cpp"
#undef GetModuleFileNameW
int wmain(int argc,wchar_t** argv){if(argc!=3)return 1;selected_path=argv[1];bool good=host_ok();selected_path=argv[2];bool old=host_ok();std::printf("current=%d old=%d\n",good,old);return good&&!old?0:2;}
