#include "game/damage.h"
#include "game/damage_policy.h"
#include "game/mem.h"
#include "game/farhook.h"
#include "core/log.h"
#include <atomic>
#include <cstring>
#include <Windows.h>
namespace heilong::damage {
// 2976 native +0x17ae1b1 reads arg11 at entry RSP+0x58. Preserve all five byte flags.
using Native=unsigned char(*)(A,std::uint16_t,std::uint64_t,std::int64_t,A,unsigned char,unsigned char,unsigned char,unsigned char,unsigned char,std::int64_t*);
namespace {
Native original{};std::atomic<std::uint64_t> calls{},accepted{},rejected{},overflow{};std::atomic<unsigned> last_reason{};std::atomic<std::uint32_t> last_character{};std::atomic<unsigned> sampleWyvern{},sampleStar{},sampleOther{};thread_local unsigned depth{};bool installed{};
struct Memory {unsigned bytes{};bool read(A p,void*out,std::size_t n){if(n>256||bytes+n>8192)return false;bytes+=unsigned(n);return fp::mem::ReadBytes(p,out,n);}};
unsigned char callback(A owner,std::uint16_t status,std::uint64_t basis,std::int64_t delta,A source,unsigned char a,unsigned char b,unsigned char c,unsigned char d,unsigned char e,std::int64_t*out){
 ++calls;auto adjusted=delta;
 if(depth==0&&status==0&&delta<0){Memory m;Qualification q;unsigned reason{};
  if(qualify(m,fp::mem::Game().base,source,q,reason)){
   if(scale(status,delta,adjusted)){++accepted;last_character=q.character;}else ++overflow;
  }else {++rejected;last_reason=reason;}
  auto& sample=q.character==1004233?sampleWyvern:q.character==1000799?sampleStar:sampleOther;
  if(sample.fetch_add(1)<64){
   std::uint32_t id{};A table{},marker{},root{};fp::mem::Read32(source+0x60,&id);fp::mem::ReadPtr(source+0x68,&table);fp::mem::ReadPtr(table+0x20,&marker);fp::mem::ReadPtr(marker+0x18,&root);const char* name=fp::mem::RttiShort(source);
   LOG("[damage-event] source=%p type=%s actor_id=%08x table=%p marker=%p root=%p status=%u before=%lld after=%lld reason=%u character=%u",(void*)source,name?name:"unrecognized",id,(void*)table,(void*)marker,(void*)root,status,delta,adjusted,reason,q.character);
  }
 }
 struct Guard{Guard(){++depth;}~Guard(){--depth;}} guard;
 return original(owner,status,basis,adjusted,source,a,b,c,d,e,out);
}
}
bool Preflight(){
 const A base=fp::mem::Game().base;constexpr A rva=0x17ae080;
 constexpr unsigned char expected[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x6c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x57,0x48,0x83,0xec,0x70,0x49,0x8b,0xc1,0x49,0x8b,0xe8,0x0f,0xb7,0xda,0x48,0x8b,0xf1,0x4d,0x85,0xc9};
 unsigned char bytes[sizeof(expected)]{};
 if(!fp::mem::ReadBytes(base+rva,bytes,sizeof(bytes))||std::memcmp(bytes,expected,sizeof(bytes))){LOG_ERR("[damage] 2976 entry bytes changed or unreadable; no forced hook");return false;}
 return true;
}
bool Install(){
 if(installed)return true;if(!Preflight())return false;const A base=fp::mem::Game().base;constexpr A rva=0x17ae080;
 char why[256]{};
 if(!fp::farhook::Install("DeepstarDamage100",base+rva,reinterpret_cast<void*>(&callback),reinterpret_cast<void**>(&original),why,sizeof(why))){LOG_ERR("[damage] hook refused: %s",why);return false;}
 installed=true;LOG("[damage] installed +0x17ae080; multiplier=100; only negative HP from uniquely owned Deepstar source actors");return true;
}
void Report(){static ULONGLONG last{};auto now=GetTickCount64();if(now-last<10000)return;last=now;
 LOG("[damage] calls=%llu scaled=%llu rejected=%llu overflow=%llu last_reject=%u character=%u",calls.load(),accepted.load(),rejected.load(),overflow.load(),last_reason.load(),last_character.load());}
}
extern "C" __declspec(dllexport) unsigned long long HeiLong2ScaledDamageEvents(){return heilong::damage::accepted.load();}
