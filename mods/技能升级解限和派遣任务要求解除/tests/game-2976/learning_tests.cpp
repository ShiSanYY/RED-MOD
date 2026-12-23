#include "learning_policy.hpp"
#include "request_style.hpp"
#include <map>
#include <cassert>
#include <cstring>
#include <iostream>
using namespace jineng;
struct Memory {
 std::map<A,unsigned char> bytes;
 template<class T> void put(A a,T value){auto p=reinterpret_cast<unsigned char*>(&value);for(unsigned i=0;i<sizeof(T);++i)bytes[a+i]=p[i];}
 bool read(A a,void* out,std::size_t n){auto p=static_cast<unsigned char*>(out);for(std::size_t i=0;i<n;++i){auto f=bytes.find(a+i);if(f==bytes.end())return false;p[i]=f->second;}return true;}
 bool writable(A a,unsigned n){return a==0x160000&&n==4;}
};
int main(){
 constexpr A c=0x100000,owner=0x110000,components=0x120000,index=0x130000,materials=0x140000,total=0x150000,result=0x160000;
 for(const auto& t:auto_targets){
  Memory m;m.put(c,A(0x55be238));m.put(c+8,owner);m.put(owner+0x68,components);m.put(components+0x150,c);m.put(owner+0xa0,A(0x170000));m.put(c+0x18,A(0x200000));
  m.put(index,std::uint16_t(t.knowledge));m.put(0x200000+t.knowledge*24,0u);
  m.put(0x6d69a98,A(0x300000));m.put(0x300008,6713u);m.put(0x300058,A(0x400000));m.put(0x400000+t.knowledge*8,A(0x500000));m.put(0x500000,t.knowledge_key);m.put(0x500090,t.cap);
  m.put(0x6d69af0,A(0x600000));m.put(0x600008,2069u);m.put(0x600058,A(0x700000));m.put(0x700000+t.skill*8,A(0x800000));m.put(0x800000,t.key);m.put(0x8000a0,std::uint16_t(t.knowledge));
  m.put(materials,A(0));m.put(materials+8,0u);m.put(materials+12,0u);m.put(total,std::uint16_t(0));
  auto check=[&](unsigned level,unsigned reason=0x13){return free_skill_request(m,0,c,index,level,reason,materials,total,result);};
  assert(check(1)&&check(t.cap)&&check(1,0x14));
  for(unsigned reason:{14u,15u,22u}){
   assert(!check(1,reason));
   assert(free_skill_request(m,0,c,index,1,reason,materials,total,result,true));
   assert(!free_skill_request(m,0,c,index,t.cap+1,reason,materials,total,result,true));
  }
  assert(!check(0)&&!check(t.cap+1)&&!check(1,7));
  m.put(c,A(0x5b2ba70));assert(check(1));
  m.put(c,A(0x555555));assert(!check(1));m.put(c,A(0x55be238));
  m.put(index,std::uint16_t(10));assert(!check(1));m.put(index,std::uint16_t(t.knowledge));
  m.put(0x200000+t.knowledge*24,t.cap);assert(!check(t.cap));m.put(0x200000+t.knowledge*24,0u);
  m.put(0x500090,t.cap+1);assert(!check(1));m.put(0x500090,t.cap);
  m.put(0x800000,t.key+1);assert(!check(1));m.put(0x800000,t.key);
  m.put(materials,A(0x900000));assert(!check(1));m.put(materials,A(0));
  m.put(total,std::uint16_t(1));assert(!check(1));m.put(total,std::uint16_t(0));
  m.put(owner+0xa0,A(0));assert(!check(1));m.put(owner+0xa0,A(0x170000));
  m.put(components+0x150,c+8);assert(!check(1));
 }
 // A multi-level definition must select its requested level, not its first record.
 Memory m;constexpr A root=0xa00000,levels=0xb00000,records=0xc00000;
 m.put(root+0x88,levels);
 for(unsigned i=0;i<5;++i){
  m.put(levels+i*0xe8+0x78,records+i*0x100);
  m.put(levels+i*0xe8+0x80,1u);m.put(levels+i*0xe8+0x84,1u);
  m.put(records+i*0x100+0x44,static_cast<unsigned char>(i==4?5:i));
 }
 unsigned char reason{};unsigned expected[]={22,14,15,19,20};
 for(unsigned i=0;i<5;++i){assert(learning_reason(m,root,i+1,5,reason));assert(reason==expected[i]);}
 assert(!learning_reason(m,root,0,5,reason)&&!learning_reason(m,root,6,5,reason));
 m.put(levels+0x80,2u);assert(!learning_reason(m,root,1,5,reason));
 m.put(levels+0x84,2u);m.put(records+0x58+0x44,static_cast<unsigned char>(3));
 assert(learning_reason(m,root,1,5,reason)&&reason==19);
 m.put(records+0x58+0x44,static_cast<unsigned char>(6));assert(!learning_reason(m,root,1,5,reason));
 std::cout<<"PASS: 174 skill identities, client/server types, original caps, no quest rows, no existing charges discarded, owner and malformed-state rejection\n";
}
