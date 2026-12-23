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
 auto base=std::strtoull(argv[2],nullptr,16);std::size_t checked=0;bool ok=true;
 for(const auto& s:jineng::specs){jineng::A at{};std::uint64_t value{};
  if(!jineng::resolve(m,base,s,at)||!m.read(at,&value,s.width)||value!=s.value){ok=false;break;}++checked;}
 jineng::A table{},array{},root{},entry{};unsigned count{},key{};std::uint16_t selected{};
 ok=ok&&jineng::ptr(m,base+0x6d69ae0,table)&&jineng::read(m,table+8,count)&&count==28
 &&jineng::read(m,table+0xaa,selected)&&selected==19&&jineng::ptr(m,table+0x58,array)
 &&jineng::ptr(m,array+19*8,root)&&jineng::read(m,root,key)&&key==1000012;
 for(unsigned i=1;ok&&i<5;++i){std::uint16_t name{},condition{};
  ok=jineng::vector(m,root+0x68,5,4,i,entry)&&jineng::read(m,entry,name)&&name==30951+i
  &&jineng::read(m,entry+2,condition)&&condition==65535;if(ok)++checked;}
 CloseHandle(m.process);
 std::printf("{\"read_only\":true,\"valid\":%s,\"applied_fields_verified\":%zu,\"bytes_read\":%zu,\"writability_checked\":false}\n",ok?"true":"false",checked,m.used);
 return ok?0:3;
}
