// Original native request builder executes only inside this isolated fixture.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
using A=std::uintptr_t;
void check(bool x){if(!x)std::abort();}
template<class T>void put(void* p,unsigned o,T v){std::memcpy(static_cast<unsigned char*>(p)+o,&v,sizeof(v));}
template<class T>T get(void* p,unsigned o){T v{};std::memcpy(&v,static_cast<unsigned char*>(p)+o,sizeof(v));return v;}
std::array<unsigned char,0x80> event{},player{},target{};
std::array<unsigned char,7> payload{};
unsigned tls_calls{},lookup_calls{},alloc_calls{},enqueue_calls{};
bool fail_alloc{};
A descriptor=0xabcdef00,queue=0x12345600;
void tls(){++tls_calls;}
A lookup(A,unsigned id,unsigned mask){++lookup_calls;check(id==0x7e8&&mask==0x1234);return descriptor;}
A alloc(A,unsigned size){++alloc_calls;check(size==7);return fail_alloc?0:A(event.data());}
void enqueue(A q,A e,A desc,A zero){
 ++enqueue_calls;check(q==queue&&e==A(event.data())&&desc==descriptor&&!zero);
 check(get<unsigned>(event.data(),0x30)==1&&get<unsigned>(event.data(),0x40)==0);
 check(get<A>(event.data(),0x48)==0&&get<unsigned>(event.data(),0x54)==0);
 check(get<unsigned>(event.data(),0x50)==get<unsigned>(player.data(),0x60));
 check(get<unsigned>(event.data(),0x58)==get<unsigned>(player.data(),0x58));
 check(get<A>(event.data(),0x60)==descriptor&&get<unsigned short>(event.data(),0x68)==7&&event[0x78]==1);
 check(payload[0]==0xe8&&payload[1]==7&&payload[2]==0xff);
 check(get<unsigned>(payload.data(),3)==get<unsigned>(target.data(),0x60));
}
int main(int argc,char** argv){
 check(argc==2);std::array<unsigned char,343> code{};FILE* f=std::fopen(argv[1],"rb");check(f!=nullptr);
 check(std::fread(code.data(),1,code.size(),f)==code.size()&&std::fgetc(f)==EOF);std::fclose(f);
 auto mem=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x7000000,MEM_RESERVE,PAGE_READWRITE));check(mem!=nullptr);
 auto page=[&](unsigned off){check(VirtualAlloc(mem+(off&~0xfffu),0x1000,MEM_COMMIT,PAGE_EXECUTE_READWRITE)!=nullptr);};
 page(0x2acd5f0);std::memcpy(mem+0x2acd5f0,code.data(),code.size());
 auto stub=[&](unsigned off,A fn){page(off);unsigned char jump[]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};put(jump,2,fn);std::memcpy(mem+off,jump,sizeof(jump));};
 stub(0x143b260,A(&tls));stub(0x143b2c0,A(&lookup));stub(0x1439060,A(&alloc));stub(0x27745f0,A(&enqueue));
 for(unsigned off:{0x6a65564u,0x6d69680u,0x6cdb8d0u,0x6cf6b68u})page(off);
 put(mem,0x6a65564,0x1234u);put(mem,0x6d69680,queue);put(mem,0x6cdb8d0,0u);put(mem,0x6cf6b68,0x5678u);
 FlushInstructionCache(GetCurrentProcess(),mem,0x7000000);
 using Native=A(*)(A,unsigned*,A,A,A,A);auto call=reinterpret_cast<Native>(mem+0x2acd5f0);
 unsigned cases=0;
 for(unsigned who:{0xa0100001u,0xa0100321u})for(unsigned corpse:{0xb010037du,0xb010ffffu})for(unsigned route:{0u,7u}){
  event.fill(0xcc);payload.fill(0);put(event.data(),0x70,A(payload.data()));
  put(player.data(),0x58,route);put(player.data(),0x60,who);put(target.data(),0x60,corpse);
  unsigned result=~0u;unsigned before=enqueue_calls;
  check(call(0,&result,0,1,A(player.data()),A(target.data()))==A(&result));
  check(result==0&&enqueue_calls==before+1);++cases;
 }
 unsigned result=~0u,before=tls_calls;
 call(0,&result,0,0,A(player.data()),A(target.data()));check(result==0&&tls_calls==before);++cases;
 call(0,&result,0,1,0,A(target.data()));check(result==0x5678&&tls_calls==before);++cases;
 fail_alloc=true;before=enqueue_calls;call(0,&result,0,1,A(player.data()),A(target.data()));check(result==0&&enqueue_calls==before);++cases;
 check(tls_calls==9&&lookup_calls==9&&alloc_calls==9&&enqueue_calls==8);
 VirtualFree(mem,0,MEM_RELEASE);
 std::printf("PASS %u original-native request cases; seven-byte payload, player/target/route, once-only enqueue, no animation calls; isolated process only\n",cases);
}
