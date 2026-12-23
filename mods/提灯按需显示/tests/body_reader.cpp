#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "body_follow.hpp"
#include <cstdio>
#include <cstdlib>
struct Remote {
    HANDLE process{};std::size_t used{};
    bool read(std::uintptr_t at,void* out,std::size_t n){
        if(at<0x10000||!n||n>512||at>0x800000000000ULL-n||used+n>16384)return false;
        used+=n;SIZE_T done{};return ReadProcessMemory(process,reinterpret_cast<void*>(at),out,n,&done)&&done==n;
    }
    std::uintptr_t ptr(std::uintptr_t a){std::uintptr_t p{};if(!read(a,&p,8)||p<0x10000)throw 1;return p;}
};
int main(int argc,char** argv){
    if(argc!=3)return 1;auto base=std::strtoull(argv[2],nullptr,16);
    Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10))};if(!m.process)return 2;
    bool ok=false,rejected=false;std::uint32_t mask{},key{},stage{};
    try{
        auto actor=m.ptr(m.ptr(m.ptr(m.ptr(base+0x6c2d9f0)+0x30)+0x58)+0xd8);
        auto ctrl=m.ptr(m.ptr(actor+0x68)+0x40),state=m.ptr(m.ptr(m.ptr(ctrl+0x130))+8);
        auto player=m.ptr(m.ptr(m.ptr(state+0x50)+8)-0x28+0x200);
        lantern::BodyFollow<Remote> f(m,base);stage=1;f.scope(player,true);
        stage=2;auto body=f.current(player,1);stage=3;key=body.clip.name_key;
        std::fprintf(stderr,"body refs=%p,%p rate=%g times=%g,%g,%g,%g\n",body.reference70,body.reference80,body.rate,body.start,body.end,body.current,body.previous);
        for(auto wrapper:{std::uintptr_t(body.clip.name_space),m.ptr(std::uintptr_t(body.clip.resource)+0x18)}){
            char name[240]{};if(m.read(m.ptr(wrapper),name,239))std::fprintf(stderr,"name=%s\n",name);
        }
        f.binding(body,true);stage=4;mask=f.mask(body);ok=true;
        try{f.scope(player+0x100,true);}catch(...){rejected=true;}
    }catch(...){std::fprintf(stderr,"failed stage %u key %x\n",stage,key);}
    CloseHandle(m.process);std::printf("{\"valid\":%s,\"other_rejected\":%s,\"mask\":%u,\"body_key\":%u,\"bytes_read\":%llu}\n",ok?"true":"false",rejected?"true":"false",mask,key,static_cast<unsigned long long>(m.used));return ok&&rejected?0:3;
}
