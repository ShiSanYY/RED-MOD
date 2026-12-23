#include "element_policy.hpp"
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
  constexpr A globals[]={0x6d778c0,0x6d69a98,0x6d6be70};constexpr unsigned counts[]={31,6713,1119};
  for(unsigned i=0;i<3;++i){blocks[globals[i]].resize(8);auto t=alloc(0xa0);set(globals[i],t);set(t+8,counts[i]);set(t+0x58,alloc(counts[i]*8));}
  for(const auto&s:specs){auto t=get(globals[s.kind]),a=get(t+0x58),root=get(a+s.row*8);if(!root){root=alloc(0x240);set(a+s.row*8,root);set(root,s.key);}
   auto off=s.kind==0?0x58:s.kind==1?0x88:0xa0;auto stride=s.kind==0?0x98:s.kind==1?0xe8:0x120;
   auto p=vec(root+off,s.outer_count,stride)+s.outer*stride;
   if(s.kind==1)p=vec(p+0x78,s.inner_count,0x58)+s.inner*0x58;
   std::memcpy(buffer(p+s.offset,s.width),&s.old,s.width);
  }
 }
};

struct Elements:Fake {
 A list{};
 Elements(){
  blocks[0x6d69ac0].resize(8);blocks[0x6d6aa20].resize(8);
  auto t=alloc(0xc0),a=alloc(28*8),r=alloc(0xc0);
  set(A(0x6d69ac0),t);set(t+8,28u);set(t+0xaa,std::uint16_t(19));set(t+0x58,a);set(a+19*8,r);set(r,1000012u);
  list=vec(r+0x68,5,4);
  auto c=alloc(0x90),ca=alloc(10798*8);set(A(0x6d6aa20),c);set(c+8,10798u);set(c+0x58,ca);
  for(unsigned i=0;i<5;++i){
   set(list+4*i,std::uint16_t(30951+i));set(list+4*i+2,std::uint16_t(i?9198+i:65535));if(!i)continue;
   auto cr=alloc(0x28),l=alloc(0x18),left=alloc(0x28),right=alloc(0x20);
   set(ca+(9198+i)*8,cr);set(cr,0xf68b9+i);set(cr+0x18,l);set(l,A(0x59c2700));set(l+8,left);set(l+16,right);
   set(left,A(0x5950ca0));set(left+0x18,std::uint16_t(4883+i));set(left+0x1c,1u);
   set(right,A(0x5951318));set(right+0x18,0x983475f8u);
  }
 }
};
int main(){
 Elements f;std::vector<Edit> e;assert(prepare_all(f,0,true,true,e)&&e.size()==599);
 auto expected=f.blocks;for(const auto& x:e){auto it=expected.upper_bound(x.at);--it;std::memcpy(it->second.data()+x.at-it->first,&x.value,x.width);}
 assert(commit(f,e)&&f.blocks==expected);
 Elements disabled;assert(prepare_all(disabled,0,false,true,e)&&e.size()==147);assert(prepare_all(disabled,0,false,false,e)&&e.empty());
 for(int n=595;n<599;++n){Elements fail;assert(prepare_all(fail,0,true,true,e));auto before=fail.blocks;fail.fail=n;assert(!commit(fail,e)&&fail.blocks==before);}
 Elements bad;bad.set(bad.list+18,std::uint16_t(65534));auto before=bad.blocks;assert(!prepare_all(bad,0,true,true,e)&&e.empty()&&bad.blocks==before);
 Elements ro;ro.readonly=true;assert(!prepare_all(ro,0,true,true,e)&&e.empty());
 Elements identity;auto ca=identity.get(identity.get(0x6d6aa20)+0x58),cr=identity.get(ca+9199*8),logic=identity.get(cr+0x18),left=identity.get(logic+8);
 for(A offset:{A(0),A(0x18),A(0x1c)}){auto saved=identity.blocks;identity.set(left+offset,0u);assert(!prepare_all(identity,0,true,true,e)&&e.empty());identity.blocks=saved;}
 std::cout<<"PASS: 599 atomic edits; four F3 gates only; other bytes unchanged; disabled; identity mismatch; all four rollback positions; read-only rejection\n";
}
