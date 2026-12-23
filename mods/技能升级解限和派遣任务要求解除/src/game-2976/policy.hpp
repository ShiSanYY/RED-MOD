#pragma once
#include <cstdint>
#include <vector>
#include <limits>
namespace jineng {
using A=std::uintptr_t;
struct Spec {unsigned kind,row,key,outer,outer_count,inner,inner_count,offset,width;std::uint64_t old,value;};
#include "generated_plan.hpp"
struct Edit {A at; unsigned width;std::uint64_t old,value;};
template<class M,class T> bool read(M& m,A p,T& v){return m.read(p,&v,sizeof(v));}
inline bool pointer(A p){return p>=0x10000 && p<0x0000800000000000ULL;}
template<class M> bool ptr(M& m,A p,A& v){return read(m,p,v)&&pointer(v);}
template<class M> bool vector(M& m,A at,unsigned count,unsigned stride,unsigned index,A& result){
 A data{};unsigned n{},cap{};
 if(!ptr(m,at,data)||!read(m,at+8,n)||!read(m,at+12,cap)||n!=count||n>cap||cap>10000||index>=n)return false;
 result=data+A(index)*stride;return pointer(result)&&result>=data;
}
template<class M> bool resolve(M& m,A base,const Spec& s,A& at){
 constexpr A globals[]={0x6d778c0,0x6d69a98,0x6d6be70};
 constexpr unsigned counts[]={31,6713,1119};
 if(s.kind>2||s.row>=counts[s.kind]||(s.width!=1&&s.width!=2&&s.width!=4))return false;
 A table{},array{},root{},outer{};unsigned count{},key{};
 if(!ptr(m,base+globals[s.kind],table)||!read(m,table+8,count)||count!=counts[s.kind]||!ptr(m,table+0x58,array)
 ||!ptr(m,array+s.row*8,root)||!read(m,root,key)||key!=s.key)return false;
 unsigned offset=s.kind==0?0x58:s.kind==1?0x88:0xa0;
 unsigned stride=s.kind==0?0x98:s.kind==1?0xe8:0x120;
 if(!vector(m,root+offset,s.outer_count,stride,s.outer,outer))return false;
 if(s.kind==1 && !vector(m,outer+0x78,s.inner_count,0x58,s.inner,outer))return false;
 const unsigned size=s.kind==0?0x98:s.kind==1?0x58:0x120;
 if(s.offset+s.width>size)return false;
 at=outer+s.offset;return pointer(at)&&(at%s.width)==0;
}
template<class M> bool prepare(M& m,A base,bool skills,bool dispatch,std::vector<Edit>& edits){
 edits.clear();
 for(const auto& s:specs){
  if((s.kind==2&&!dispatch)||(s.kind!=2&&!skills))continue;
  A at{};std::uint64_t value{};
  if(!resolve(m,base,s,at)||!m.read(at,&value,s.width)||value!=s.old||!m.writable(at,s.width)){edits.clear();return false;}
  edits.push_back({at,s.width,s.old,s.value});
 }
 return true;
}
template<class M> bool commit(M& m,const std::vector<Edit>& edits){
 std::size_t done=0;
 for(;done<edits.size();++done){const auto&e=edits[done];if(!m.exchange(e.at,e.width,e.old,e.value))break;}
 if(done==edits.size())return true;
 while(done){const auto&e=edits[--done];m.exchange(e.at,e.width,e.value,e.old);}
 return false;
}
}
