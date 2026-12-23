#include "controlled_actor.hpp"
#include <cstdio>
#include <cstdlib>
struct Remote {HANDLE h;unsigned used{}; bool read(std::uintptr_t a,void* p,std::size_t n){if(a<65536||!n||n>512||used+n>65536)return false;used+=unsigned(n);SIZE_T got{};return ReadProcessMemory(h,(const void*)a,p,n,&got)&&got==n;}};
int main(int argc,char** argv){if(argc!=3)return 1;Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10))};if(!m.h)return 2;auto base=std::strtoull(argv[2],nullptr,0);survival::live::Player p;survival::live::ResourceRoot r;survival::live::Necklace n;bool a=survival::live::current(m,base,p),b=a&&survival::live::resource_owner(m,base,0,r),c=a&&survival::live::necklace(m,base,p,p.actor,n);std::printf("player=%u resource=%u entries=%u necklace_equipped=%u bytes=%u\n",a,b,r.count,c,m.used);CloseHandle(m.h);return a&&b?0:3;}
