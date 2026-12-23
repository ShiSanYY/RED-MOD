#include "E:/RED MOD/mods/滑翔弓模型闪现修复/src/game-2949/vendor/observer_host.hpp"
#include <cstdio>
int wmain(int argc,wchar_t** argv){if(argc!=3)return 1;bool good=meditation::observer_host::supported_file(argv[1]);bool old=meditation::observer_host::supported_file(argv[2]);std::printf("current=%d old=%d\n",good,old);return good&&!old?0:2;}
