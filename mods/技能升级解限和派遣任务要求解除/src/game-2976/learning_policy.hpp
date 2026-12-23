#pragma once
#include "policy.hpp"
#include "auto_targets.hpp"
namespace jineng {
// Only character-skill learning, never quest completion or general knowledge grants.
template<class M> bool free_skill_request(M& m,A base,A component,A index,unsigned wanted,
 unsigned reason,A materials,A total,A result,bool automatic=false){
 if(reason!=0x13&&reason!=0x14&&!(automatic&&(reason==14||reason==15||reason==22)))return false;
 std::uint16_t row{};if(!read(m,index,row))return false;
 const AutoTarget* target=nullptr;
 for(const auto& t:auto_targets)if(t.knowledge==row){target=&t;break;}
 if(!target||!wanted||wanted>target->cap)return false;
 A vt{},owner{},components{},back{},controller{},data{},table{},array{},root{},skill{};
 unsigned count{},key{},cap{},current{};std::uint16_t linked{};
 if(!ptr(m,component,vt)||(vt!=base+0x55be238&&vt!=base+0x5b2ba70)
  ||!ptr(m,component+8,owner)||!ptr(m,owner+0x68,components)||!ptr(m,components+0x150,back)||back!=component
  ||!ptr(m,owner+0xa0,controller)||!ptr(m,component+0x18,data)
  ||!read(m,data+row*24,current)||current>=wanted||current>target->cap
  ||!ptr(m,base+0x6d69a98,table)||!read(m,table+8,count)||count!=6713
  ||!ptr(m,table+0x58,array)||!ptr(m,array+row*8,root)
  ||!read(m,root,key)||key!=target->knowledge_key||!read(m,root+0x90,cap)||cap!=target->cap
  ||!ptr(m,base+0x6d69af0,table)||!read(m,table+8,count)||count!=2069
  ||!ptr(m,table+0x58,array)||!ptr(m,array+target->skill*8,skill)
  ||!read(m,skill,key)||key!=target->key||!read(m,skill+0xa0,linked)||linked!=row)return false;
 // Native callers pass an empty charge vector and zero total. Never discard allocations.
 A entries{};unsigned size{},capacity{};std::uint16_t charges{};
 return read(m,materials,entries)&&!entries&&read(m,materials+8,size)&&!size
  &&read(m,materials+12,capacity)&&!capacity&&read(m,total,charges)&&!charges
  &&m.writable(result,4);
}
}
