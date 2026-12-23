#include <windows.h>
#include "bone_follow.hpp"
#include <cstdio>
#include <cstdlib>
struct Remote {
    HANDLE handle{};unsigned used{};FILE* trace{};
    bool read(std::uintptr_t a,void* out,std::size_t n){
        if(a<0x10000||!n||n>512||a>0x800000000000ULL-n||used+n>131072)return false;
        used+=unsigned(n);SIZE_T done{};
        bool ok=ReadProcessMemory(handle,reinterpret_cast<void*>(a),out,n,&done)&&done==n;
        if(ok&&trace){std::uint32_t size=std::uint32_t(n);std::fwrite(&a,8,1,trace);std::fwrite(&size,4,1,trace);std::fwrite(out,1,n,trace);}return ok;
    }
};
int main(int argc,char** argv){
    if(argc!=4)return 1;Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10))};if(!m.handle)return 2;
    m.trace=std::fopen(argv[3],"wb");if(!m.trace){CloseHandle(m.handle);return 4;}
    mounted::Snapshot s{};bool ok=mounted::View<Remote>{m,std::strtoull(argv[2],nullptr,16)}.snapshot(s);
    mounted::View<Remote> view{m,std::strtoull(argv[2],nullptr,16)}; mounted::BoneBinding binding{};unsigned reason{};bool bone=ok&&mounted::BoneBinding::find(view,s.horse_root,binding,&reason);
    std::printf("bone=%u reason=%u index=%u\n",bone,reason,binding.index);ok=ok&&bone;std::fclose(m.trace);CloseHandle(m.handle);
    std::printf("{\"read_only\":true,\"valid\":%s,\"bytes\":%u,\"player\":\"%llx\",\"horse\":\"%llx\",\"sword_pose\":%u}\n",ok?"true":"false",m.used,(unsigned long long)s.player,(unsigned long long)s.horse,unsigned(s.models[0].pose));return ok?0:3;
}
