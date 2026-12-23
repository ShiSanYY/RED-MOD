#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "bow_memory.hpp"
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
    if(argc!=3)return 1;
    Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10))};
    if(!m.process)return 2;
    backbow::Snapshot s{};const bool ok=backbow::read(m,std::strtoull(argv[2],nullptr,16),s);CloseHandle(m.process);
    std::printf("{\"read_only\":true,\"valid\":%s,\"bytes_read\":%llu",ok?"true":"false",static_cast<unsigned long long>(m.used));
    if(ok){std::printf(",\"models\":[");bool first=true;for(const auto& x:s.models)if(x.record){if(!first)std::printf(",");first=false;std::printf("{\"socket\":\"%s\",\"pivot\":\"%s\",\"target_back\":%s}",x.socket.data(),x.pivot.data(),backbow::on_back(x.socket.data(),x.pivot.data())?"true":"false");}std::printf("]");}
    std::printf("}\n");return ok?0:3;
}
