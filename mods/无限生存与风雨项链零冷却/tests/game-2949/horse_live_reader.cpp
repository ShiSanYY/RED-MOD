#include "horse_resource.hpp"
#include <cstdio>
#include <cstdlib>
using namespace survival::live;
struct Remote {
 HANDLE handle{};FILE* trace{};unsigned bytes{};
 bool read(A p,void* out,std::size_t n){
  if(p<0x10000||p>=0x800000000000ULL||!n||n>512||bytes+n>2*1024*1024)return false;
  bytes+=unsigned(n);SIZE_T got{};
  if(!ReadProcessMemory(handle,reinterpret_cast<const void*>(p),out,n,&got)||got!=n)return false;
  std::fprintf(trace,"%llx ",static_cast<unsigned long long>(p));
  for(std::size_t i=0;i<n;++i)std::fprintf(trace,"%02x",static_cast<unsigned char*>(out)[i]);
  std::fprintf(trace,"\n");return true;
 }
};
int main(int argc,char** argv){
 if(argc!=5)return 1;
 Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10)),std::fopen(argv[4],"wb")};
 if(!m.handle||!m.trace)return 2;
 A base=std::strtoull(argv[2],nullptr,0),server=std::strtoull(argv[3],nullptr,0);
 HorseCache cache;Horse horse;unsigned reason{};unsigned accepted{},rejected{};
 bool ok=mounted(m,base,cache,horse,reason);
 for(A wanted:{A(0),server}){
  ResourceRoot root;if(!ok||!horse_root(m,base,horse,wanted,root)){ok=false;break;}
  for(unsigned i=0;i<root.count;++i){A entry=root.entries+i*0x90;std::int32_t type{};std::int64_t value{};
   if(!read(m,entry,type)){ok=false;break;}
   bool yes=horse_value(m,base,horse,wanted,entry,value);
   if(yes)++accepted;else ++rejected;
   if(yes!=(type==22)){ok=false;break;}
   if(yes)std::printf("root=%llx type=%d proposed=%lld (NOT written)\n",static_cast<unsigned long long>(root.root),type,static_cast<long long>(value));
  }
 }
 std::printf("mounted=%u reason=%u id=%x accepted=%u rejected=%u bytes=%u\n",ok,reason,horse.id,accepted,rejected,m.bytes);
 std::fclose(m.trace);CloseHandle(m.handle);return ok&&accepted==2?0:3;
}
