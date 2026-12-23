#include "horse_resource.hpp"
#include <unordered_map>
#include <fstream>
#include <functional>
#include <cstdio>
#include <cstdlib>
#include <source_location>
#include <filesystem>
using namespace survival::live;
void check(bool ok,std::source_location at=std::source_location::current()){if(!ok){std::fprintf(stderr,"FAIL line %u\n",at.line());std::abort();}}
struct Image {
 std::unordered_map<A,unsigned char> data;unsigned calls{},fail{},used{};
 std::function<void(Image&,unsigned)> mutation;
 bool read(A at,void* out,std::size_t n){
  ++calls;if(mutation)mutation(*this,calls);used+=unsigned(n);
  if(calls==fail||used>128*1024||n>512)return false;
  auto* bytes=static_cast<unsigned char*>(out);
  for(unsigned i=0;i<n;++i){auto it=data.find(at+i);if(it==data.end())return false;bytes[i]=it->second;}
  return true;
 }
 template<class T> void put(A at,T v){auto* p=reinterpret_cast<unsigned char*>(&v);for(unsigned i=0;i<sizeof(T);++i)data[at+i]=p[i];}
 void reset(){calls=fail=used=0;mutation={};}
};
int wmain(int argc,wchar_t** argv){
 check(argc==3);Image saved;A base{},server{};
 std::ifstream identity{std::filesystem::path(argv[2])};identity>>std::hex>>base>>server;check(bool(identity));
 std::ifstream trace{std::filesystem::path(argv[1])};check(bool(trace));std::string address,bytes;
 while(trace>>address>>bytes){A at=std::strtoull(address.c_str(),nullptr,16);
  for(unsigned i=0;i<bytes.size();i+=2)saved.data[at+i/2]=static_cast<unsigned char>(std::strtoul(bytes.substr(i,2).c_str(),nullptr,16));}
 Image m=saved;HorseCache cache;Horse h;unsigned reason{};
 check(mounted(m,base,cache,h,reason));check(!reason);HorseCache warm=cache;
 ResourceRoot client,remote;check(horse_root(m,base,h,0,client));check(horse_root(m,base,h,server,remote));
 A entry{};unsigned yes=0,no=0;
 for(auto root:{client,remote})for(unsigned i=0;i<root.count;++i){m.reset();std::int64_t v{};std::int32_t kind{};
  check(read(m,root.entries+i*0x90,kind));bool ok=horse_value(m,base,h,root.root,root.entries+i*0x90,v);
  check(ok==(kind==22));if(ok){check(v==315000);++yes;entry=root.entries+i*0x90;}else ++no;}
 check(yes==2&&no==38);
 // Exercise the runtime's full fallback sequence under its actual 128 KiB cap.
 m=saved;cache=warm;Horse current_h;check(mounted(m,base,cache,current_h,reason,false));std::int64_t v{};
 check(!horse_value(m,base,current_h,0,entry,v));check(horse_value(m,base,current_h,server,entry,v));
 unsigned hot_bytes=m.used;check(hot_bytes<8192);
 m=saved;check(horse_value(m,base,h,server,entry,v));unsigned total=m.calls;
 for(unsigned f=1;f<=total;++f){m=saved;m.fail=f;check(!horse_value(m,base,h,server,entry,v));}
 // Every guard read rejects a dismount; no stale Horse authorizes a write.
 for(unsigned f=1;f<=total;++f){m=saved;m.mutation=[&](Image& a,unsigned n){if(n==f)a.put<std::uint32_t>(h.hierarchy+0x1c,0);};
  check(!horse_value(m,base,h,server,entry,v));}
 for(A at:{h.slot,h.status+8,remote.root,h.player.user+0xd8,base+0x6d69190}){
  m=saved;m.put<A>(at,0);check(!horse_value(m,base,h,server,entry,v));}
 m=saved;m.put<std::int32_t>(entry,0);check(!horse_value(m,base,h,server,entry,v));
 m=saved;m.put<std::int64_t>(entry+0x18,0);check(!horse_value(m,base,h,server,entry,v));
 m=saved;m.put<std::int64_t>(entry+0x20,INT64_MAX);check(!horse_value(m,base,h,server,entry,v));
 m=saved;m.put<std::int64_t>(entry+8,-1);check(!horse_value(m,base,h,server,entry,v));
 m=saved;check(!horse_value(m,base,h,server,entry+1,v));
 m=saved;m.put<std::uint32_t>(remote.root+0x60,65);check(!horse_value(m,base,h,server,entry,v));
 A status{},actor{};m=saved;check(ptr(m,server,status)&&ptr(m,status+8,actor));
 m=saved;m.put<std::uint32_t>(actor+0x60,h.id+0x100000);check(!horse_value(m,base,h,server,entry,v));
 m=saved;m.put<A>(status,base+0x558d868);check(!horse_value(m,base,h,server,entry,v));
 // Cache misses must wait instead of repeatedly scanning an unavailable registry.
 m=saved;cache={};check(!mounted(m,base,cache,current_h,reason,false));check(reason==4);
 // A recycled pointer with a new full ID cannot pass an old snapshot.
 m=saved;m.put<std::uint32_t>(h.actor+0x60,h.id+0x100000);check(!horse_value(m,base,h,server,entry,v));
 // Repeated dismount/remount and new-ID replacement, based on captured links.
 for(unsigned i=0;i<1000;++i){
  m=saved;cache=warm;m.put<std::uint32_t>(h.hierarchy+0x1c,0);
  check(!mounted(m,base,cache,current_h,reason));check(cache.actor==0);
  m.reset();m.put<std::uint32_t>(h.hierarchy+0x1c,h.id);check(mounted(m,base,cache,current_h,reason));
  auto previous=current_h;m.reset();m.put<std::uint32_t>(h.hierarchy+0x1c,h.id+0x100000);
  m.put<std::uint32_t>(h.actor+0x60,h.id+0x100000);m.put<std::uint32_t>(actor+0x60,h.id+0x100000);
   check(!horse_value(m,base,previous,server,entry,v));m.reset();
   bool next=mounted(m,base,cache,current_h,reason);if(!next)std::fprintf(stderr,"remount reason=%u\n",reason);check(next);
  m.reset();check(horse_value(m,base,current_h,server,entry,v));
 }
 std::printf("PASS real snapshot: 2 stamina records accepted, 38 others rejected; %u read failures + %u mid-read dismounts; stale/cache/type/bounds guards; 1000 dismount/remount/reused-ID cycles; hot lookup %u bytes. Not gameplay acceptance.\n",total,total,hot_bytes);
}
