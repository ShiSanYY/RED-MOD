#pragma once
#include "policy.hpp"
namespace jineng {
// Only the four ElementalSelectSlot records. No knowledge levels or quest flags.
template<class M> bool prepare_elements(M& m,A base,std::vector<Edit>& edits){
 std::vector<Edit> pending;
 A table{},array{},root{},entry{},conditions{},condition_array{};unsigned count{},key{};std::uint16_t slot{};
 if(!ptr(m,base+0x6d69ac0,table)||!read(m,table+8,count)||count!=28
 ||!read(m,table+0xaa,slot)||slot!=19||!ptr(m,table+0x58,array)
 ||!ptr(m,array+19*8,root)||!read(m,root,key)||key!=1000012
 ||!ptr(m,base+0x6d6aa20,conditions)||!read(m,conditions+8,count)||count!=10798
 ||!ptr(m,conditions+0x58,condition_array))return false;
 for(unsigned i=0;i<5;++i){
  std::uint16_t name{},condition{};
  if(!vector(m,root+0x68,5,4,i,entry)||!read(m,entry,name)||name!=30951+i
  ||!read(m,entry+2,condition)||condition!=(i?9198+i:65535))return false;
  if(!i)continue;
  A cr{},logic{},left{},right{},vt{},context{};std::uint16_t knowledge{};unsigned level{},equip{};std::uint8_t dynamic{};
  if(!ptr(m,condition_array+condition*8,cr)||!read(m,cr,key)||key!=0xf68b9+i
  ||!ptr(m,cr+0x18,logic)||!read(m,logic,vt)||vt!=base+0x59c2700
  ||!ptr(m,logic+8,left)||!ptr(m,logic+16,right)
  ||!read(m,left,vt)||vt!=base+0x5950ca0||!read(m,left+0x10,context)||context!=0
  ||!read(m,left+0x18,knowledge)||knowledge!=4883+i
  ||!read(m,left+0x1c,level)||level!=1||!read(m,left+0x20,dynamic)||dynamic!=0
  ||!read(m,right,vt)||vt!=base+0x5951318||!read(m,right+0x18,equip)||equip!=0x983475f8
  ||!m.writable(entry+2,2))return false;
  pending.push_back({entry+2,2,condition,65535});
 }
 edits.insert(edits.end(),pending.begin(),pending.end());return true;
}
template<class M> bool prepare_all(M& m,A base,bool skills,bool dispatch,std::vector<Edit>& edits){
 if(!prepare(m,base,skills,dispatch,edits))return false;
 if(skills&&!prepare_elements(m,base,edits)){edits.clear();return false;}
 return true;
}
}
