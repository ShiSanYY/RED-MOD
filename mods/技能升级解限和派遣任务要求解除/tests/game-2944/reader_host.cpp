#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "element_policy.hpp"
#include <cstdio>
#include <cstdlib>
struct Remote {
 HANDLE process{};std::size_t used{};
 bool read(jineng::A at,void* out,std::size_t n){
  if(at<0x10000||!n||n>512||at>0x800000000000ULL-n||used+n>4*1024*1024)return false;
  used+=n;SIZE_T done{};return ReadProcessMemory(process,reinterpret_cast<void*>(at),out,n,&done)&&done==n;
 }
 // Dry run checks identities and baseline values only. It never commits edits
 // and makes no claim that a remote page has writable protection.
 bool writable(jineng::A,unsigned){return true;}
};
int main(int argc,char** argv){
 if(argc!=3)return 1;
 Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10))};if(!m.process)return 2;
 auto base=std::strtoull(argv[2],nullptr,16);std::vector<jineng::Edit> first,second;
 bool ok=jineng::prepare_all(m,base,true,true,first)&&jineng::prepare_all(m,base,true,true,second)&&first.size()==second.size();
 if(ok)for(unsigned i=0;i<first.size();++i)if(first[i].at!=second[i].at||first[i].old!=second[i].old||first[i].value!=second[i].value||first[i].width!=second[i].width)ok=false;
 CloseHandle(m.process);
 std::printf("{\"read_only\":true,\"valid\":%s,\"edits_checked_twice\":%zu,\"bytes_read\":%zu,\"writability_checked\":false}\n",ok?"true":"false",first.size(),m.used);
 return ok?0:3;
}
