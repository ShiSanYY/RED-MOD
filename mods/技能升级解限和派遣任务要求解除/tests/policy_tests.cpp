#include "policy.hpp"
#include <map>
#include <cassert>
#include <cstring>
#include <iostream>
using namespace jineng;
struct Fake {
 std::map<A,std::vector<unsigned char>> blocks;A next=0x10000000;bool readonly=false;int fail=-1,calls=0;
 A alloc(unsigned n){auto p=next;next+=(n+255)&~A(255);blocks[p].resize(n);return p;}
 unsigned char* buffer(A p,std::size_t n){auto it=blocks.upper_bound(p);if(it==blocks.begin())return nullptr;--it;if(p-it->first+n>it->second.size())return nullptr;return it->second.data()+p-it->first;}
 bool read(A p,void* out,std::size_t n){auto b=buffer(p,n);if(!b)return false;std::memcpy(out,b,n);return true;}
 template<class T> void set(A p,T v){auto b=buffer(p,sizeof(v));assert(b);std::memcpy(b,&v,sizeof(v));}
 bool writable(A p,unsigned n){return !readonly&&buffer(p,n);}
 bool exchange(A p,unsigned n,std::uint64_t old,std::uint64_t value){if(calls++==fail)return false;std::uint64_t actual{};if(!read(p,&actual,n)||actual!=old)return false;std::memcpy(buffer(p,n),&value,n);return true;}
 A get(A p){A v{};assert(read(p,&v,8));return v;}
 A vec(A p,unsigned count,unsigned stride){auto data=get(p);if(!data){data=alloc(count*stride);set(p,data);set(p+8,count);set(p+12,count);}return data;}
 Fake(){
  constexpr A globals[]={0x6c3bd18,0x6c2e2d8,0x6c30308};constexpr unsigned counts[]={31,6713,1119};
  for(unsigned i=0;i<3;++i){blocks[globals[i]].resize(8);auto t=alloc(0xa0);set(globals[i],t);set(t+8,counts[i]);set(t+0x58,alloc(counts[i]*8));}
  for(const auto&s:specs){auto t=get(globals[s.kind]),a=get(t+0x58),root=get(a+s.row*8);if(!root){root=alloc(0x240);set(a+s.row*8,root);set(root,s.key);}
   auto off=s.kind==0?0x58:s.kind==1?0x88:0xa0;auto stride=s.kind==0?0x98:s.kind==1?0xe8:0x120;
   auto p=vec(root+off,s.outer_count,stride)+s.outer*stride;
   if(s.kind==1)p=vec(p+0x78,s.inner_count,0x58)+s.inner*0x58;
   std::memcpy(buffer(p+s.offset,s.width),&s.old,s.width);
  }
 }
};
int main(){
 Fake f;std::vector<Edit> edits;assert(prepare(f,0,true,true,edits));assert(edits.size()==595);
 const auto before=f.blocks;assert(commit(f,edits));
 for(const auto&e:edits){std::uint64_t v{};assert(f.read(e.at,&v,e.width)&&v==e.value);}
 auto expected=before;for(const auto&e:edits){auto it=expected.upper_bound(e.at);--it;std::memcpy(it->second.data()+e.at-it->first,&e.value,e.width);}assert(f.blocks==expected);
 assert(!prepare(f,0,true,true,edits));
 Fake disabled;assert(prepare(disabled,0,false,false,edits)&&edits.empty());
 assert(prepare(disabled,0,false,true,edits)&&edits.size()==147);assert(commit(disabled,edits));assert(prepare(disabled,0,true,false,edits)&&edits.size()==448);
 Fake bad;auto array=bad.get(bad.get(0x6c3bd18)+0x58);bad.set(bad.get(array+specs[0].row*8),unsigned(999999));auto unchanged=bad.blocks;assert(!prepare(bad,0,true,true,edits));assert(bad.blocks==unchanged);
 Fake ro;ro.readonly=true;assert(!prepare(ro,0,true,true,edits));
 Fake conflict;assert(prepare(conflict,0,true,true,edits));auto saved=conflict.blocks;conflict.fail=350;assert(!commit(conflict,edits));assert(conflict.blocks==saved);
 Fake malformed;A leaf{};assert(resolve(malformed,0,specs[0],leaf));auto table=malformed.get(0x6c3bd18);malformed.set(table+8,unsigned(32));assert(!prepare(malformed,0,true,true,edits));
 std::cout<<"PASS: exact scope, all 595 edits, untouched bytes, independent switches, wrong key/count, read-only rejection, duplicate rejection, rollback\n";
}
