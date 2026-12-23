#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "gesture_resolver.hpp"
#include <cstdio>
#include <cstdlib>
struct Remote {
    HANDLE process{};std::size_t used{};
    bool read(std::uintptr_t at,void* out,std::size_t n) {
        if(at<0x10000||!n||n>512||at>0x800000000000ULL-n||used+n>16384)return false;
        used+=n;SIZE_T done{};return ReadProcessMemory(process,reinterpret_cast<void*>(at),out,n,&done)&&done==n;
    }
};
int main(int argc,char** argv) {
    if(argc!=7)return 1;
    Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10))};
    if(!m.process)return 2;
    meditation::native::Request98 source{};
    source.clip.name_space=reinterpret_cast<void*>(std::strtoull(argv[4],nullptr,16));
    source.clip.resource=reinterpret_cast<void*>(std::strtoull(argv[5],nullptr,16));
    source.clip.name_key=std::strtoul(argv[6],nullptr,16);
    bool ok=false;
    try {
        meditation::native::ClipResolver<Remote> resolver(m,std::strtoull(argv[2],nullptr,16));
        auto r=resolver.resolve(std::strtoull(argv[3],nullptr,16),source);
        ok=r.clip.name_key==0x687aaa19&&r.clip.duration==8.f;
    } catch(...) {}
    CloseHandle(m.process);
    std::printf("{\"valid\":%s,\"bytes_read\":%llu}\n",ok?"true":"false",static_cast<unsigned long long>(m.used));
    return ok?0:3;
}
