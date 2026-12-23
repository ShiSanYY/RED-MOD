// Only PROCESS_VM_READ from reader_host; never injects/calls code in the game.
#define main equipment_reader_main
#include "reader_host.cpp"
#undef main
#include "bone_follow.hpp"
int main(int argc,char** argv){
 if(argc!=5)return 1;Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10))};if(!m.handle)return 2;
 m.trace=std::fopen(argv[4],"wb");if(!m.trace){CloseHandle(m.handle);return 4;}
 mounted::View<Remote> view{m,std::strtoull(argv[2],nullptr,16)};mounted::BoneBinding binding;
 bool ok=mounted::BoneBinding::find(view,std::strtoull(argv[3],nullptr,16),binding);
 std::fclose(m.trace);CloseHandle(m.handle);
 std::printf("{\"read_only\":true,\"valid\":%s,\"bytes\":%u,\"mesh\":\"%llx\",\"descriptor\":\"%llx\",\"index\":%u}\n",ok?"true":"false",m.used,(unsigned long long)binding.mesh,(unsigned long long)binding.descriptor,binding.index);return ok?0:3;
}
