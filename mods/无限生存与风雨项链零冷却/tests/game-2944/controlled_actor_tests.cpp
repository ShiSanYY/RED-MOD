#include "controlled_actor.hpp"
#include <unordered_map>
#include <functional>
#include <cstdio>
#include <cstdlib>
using namespace survival::live;
struct MemoryImage {
 std::unordered_map<A,unsigned char> bytes;
 unsigned reads{},fail_at{},change_at{};std::function<void(MemoryImage&)> change;
 template<class T> void put(A at,T value){auto p=reinterpret_cast<unsigned char*>(&value);for(unsigned i=0;i<sizeof(T);++i)bytes[at+i]=p[i];}
 bool read(A at,void* to,std::size_t size){
  ++reads;if(reads==change_at&&change)change(*this);if(reads==fail_at)return false;
  auto p=static_cast<unsigned char*>(to);for(unsigned i=0;i<size;++i){auto found=bytes.find(at+i);if(found==bytes.end())return false;p[i]=found->second;}return true;
 }
};
constexpr A base=0x140000000,world=0x100000,manager=0x110000,user=0x120000,client=0x130000,server=0x140000;
void check(bool v){if(!v)std::abort();}
void actor(MemoryImage& m,A a,bool is_client,std::uint32_t id){
 A t=a+0x1000,s=a+0x2000,e=a+0x3000,c=a+0x4000,list=a+0x5000;
 m.put<A>(a,base+(is_client?0x5585770:0x5b1e0c0));m.put<std::uint32_t>(a+0x60,id);m.put(a+0x68,t);
 m.put(t+0x20,s);m.put<A>(s,base+0x558d828);m.put(s+8,a);m.put(t+0x38,e);
 m.put<A>(e,base+(is_client?0x55bcb98:0x5b28f80));m.put(e+8,a);m.put(e+0x90,c);
 m.put(c+8,list);m.put<std::uint32_t>(c+0x10,1);m.put<std::uint16_t>(list+8,3659);
 m.put<std::uint16_t>(list+0xc8,9);m.put<std::int64_t>(list+0x10,1);
 m.put<A>(s+0x18,a+0x6000);m.put<A>(a+0x6000,s);m.put<A>(a+0x6058,a+0x7000);m.put<std::uint32_t>(a+0x6060,20);
}
MemoryImage scene(){
 MemoryImage m;m.put(base+0x6d691b0,world);m.put(world+0x30,manager);m.put<A>(manager,base+0x55b5f18);
 m.put(manager+0x58,user);m.put<A>(user,base+0x55b5958);m.put(user+0xd8,client);
 actor(m,client,true,101);actor(m,server,false,101);actor(m,0x160000,true,202);actor(m,0x170000,false,202);
 return m;
}
int main(){
 auto m=scene();Player p;check(current(m,base,p));check(belongs(m,base,p,client));check(belongs(m,base,p,server));check(!belongs(m,base,p,0x170000));
 Necklace n;check(necklace(m,base,p,client,n));check(n.cooldown==client+0x5028);check(necklace(m,base,p,server,n));
 auto original=m;
 ResourceRoot resource;check(resource_owner(m,base,0,resource));check(resource.actor==client&&resource.entries==client+0x7000);
 check(resource_owner(m,base,server+0x6000,resource));check(resource.entries==server+0x7000);
 check(!resource_owner(m,base,0x176000,resource));
 m.put<A>(user+0xd8,0x160000);check(!belongs(m,base,p,client));check(!belongs(m,base,p,server));
 Player next;check(current(m,base,next));check(belongs(m,base,next,0x170000));check(!belongs(m,base,next,server));
 check(!resource_owner(m,base,server+0x6000,resource));check(resource_owner(m,base,0x176000,resource));
 // Old addresses survive, but a new identity in that address must be rejected.
 m=original;m.put<std::uint32_t>(client+0x60,202);check(!belongs(m,base,p,server));
 // Same actor pointer in a disconnected old world must not authorize writes.
 m=original;m.put<A>(base+0x6d691b0,0);check(!belongs(m,base,p,server));
 m=original;m.put<A>(server,base+0x5a02398);check(!belongs(m,base,p,server));
 m=original;m.put<A>(server+0x2008,client);check(!belongs(m,base,p,server));
 m=original;m.put<A>(client+0x68,0);check(!belongs(m,base,p,server));
 m=original;m.put<std::uint16_t>(client+0x5008,3661);check(!necklace(m,base,p,client,n));
 m=original;m.put<std::uint16_t>(client+0x50c8,8);check(!necklace(m,base,p,client,n));
 m=original;m.put<std::int64_t>(client+0x5010,0);check(!necklace(m,base,p,client,n));
 m=original;m.put<std::uint32_t>(client+0x4010,65);check(!necklace(m,base,p,client,n));
 m=original;m.put<std::uint32_t>(server+0x6060,65);check(!resource_owner(m,base,server+0x6000,resource));
 m=original;m.put<A>(server+0x6000,client+0x2000);check(!resource_owner(m,base,server+0x6000,resource));
 // Every required read can fail independently; fail closed, never retain n.
 m=original;m.reads=0;check(necklace(m,base,p,client,n));unsigned total=m.reads;
 for(unsigned at=1;at<=total;++at){m=original;m.reads=0;m.fail_at=at;check(!necklace(m,base,p,client,n));}
 for(unsigned at=1;at<=8;++at){m=original;m.reads=0;m.change_at=at;m.change=[](MemoryImage& image){image.put<A>(user+0xd8,0x160000);};check(!belongs(m,base,p,server));}
 // Run the production resolver across 1000 real synthetic object transitions.
 for(unsigned i=0;i<1000;++i){
  m=scene();Player before;check(current(m,base,before));m.put<A>(user+0xd8,0x160000);Player after;
  check(current(m,base,after));check(!belongs(m,base,before,server));check(belongs(m,base,after,0x170000));
  m.put<A>(user+0xd8,client);check(!belongs(m,base,after,0x170000));check(belongs(m,base,before,server));
 }
 std::printf("Production resolver: 1000 switch/return cycles, %u read-failure points, 8 mid-read switches and stale-world/reused-address/NPC/equipment exclusions passed. Not in-game switching validation.\n",total);
}
