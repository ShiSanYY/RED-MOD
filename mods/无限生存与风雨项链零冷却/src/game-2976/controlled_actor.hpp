#pragma once
#include "observer_host.hpp"
#include <cstdint>
namespace survival::live {
using A=std::uintptr_t;
using meditation::observer_host::Memory;
template<class T> bool read(auto& m,A p,T& v){return m.read(p,&v,sizeof(v));}
inline bool ptr(auto& m,A p,A& v){return read(m,p,v)&&v>=0x10000&&v<0x800000000000ULL;}
inline bool type(auto& m,A p,A base,A rva){A v{};return ptr(m,p,v)&&v==base+rva;}
struct Player {A user{},actor{},table{},status{};std::uint32_t id{};};
inline bool still_current(auto& m,A base,const Player& p){
 A world{},manager{},user{},actor{},table{},status{},back{};std::uint32_t id{};
 return ptr(m,base+0x6d69190,world)&&ptr(m,world+0x30,manager)&&type(m,manager,base,0x55b62c8)
 &&ptr(m,manager+0x58,user)&&user==p.user&&type(m,user,base,0x55b59f0)
 &&ptr(m,user+0xd8,actor)&&actor==p.actor&&type(m,actor,base,0x5585c40)
 &&read(m,actor+0x60,id)&&id==p.id&&ptr(m,actor+0x68,table)&&table==p.table
 &&ptr(m,table+0x20,status)&&status==p.status&&type(m,status,base,0x558d868)
 &&ptr(m,status+8,back)&&back==actor;
}
inline bool current(auto& m,A base,Player& p){
 A world{},manager{},fresh{};
 if(!ptr(m,base+0x6d69190,world)||!ptr(m,world+0x30,manager)||!type(m,manager,base,0x55b62c8)
 ||!ptr(m,manager+0x58,p.user)||!type(m,p.user,base,0x55b59f0)
 ||!ptr(m,p.user+0xd8,p.actor)||!type(m,p.actor,base,0x5585c40)
 ||!read(m,p.actor+0x60,p.id)||!p.id||!ptr(m,p.actor+0x68,p.table)
 ||!ptr(m,p.table+0x20,p.status)||!type(m,p.status,base,0x558d868)
 ||!ptr(m,p.status+8,fresh)||fresh!=p.actor||!ptr(m,p.user+0xd8,fresh)||fresh!=p.actor)return false;
 return still_current(m,base,p);
}
inline bool belongs(auto& m,A base,const Player& p,A actor){
 A fresh{},table{},status{};std::uint32_t id{};
 if(!type(m,actor,base,actor==p.actor?0x5585c40:0x5b1e2b0))return false;
 return read(m,actor+0x60,id)&&id==p.id&&ptr(m,actor+0x68,table)
 &&ptr(m,table+0x20,status)&&ptr(m,status+8,fresh)&&fresh==actor
 &&ptr(m,p.user+0xd8,fresh)&&fresh==p.actor&&still_current(m,base,p);
}
inline bool status_belongs(auto& m,A base,A status){
 Player p;A actor{},table{},back{};
 return current(m,base,p)&&ptr(m,status+8,actor)&&belongs(m,base,p,actor)
 &&ptr(m,actor+0x68,table)&&ptr(m,table+0x20,back)&&back==status;
}
struct ResourceRoot {A actor{},root{},entries{};std::uint32_t count{};};
inline bool resource_owner(auto& m,A base,A wanted,ResourceRoot& out){
 out={};Player p;A root{},status{},actor{},table{},back{},entries{};std::uint32_t count{},fresh_count{};
 if(!current(m,base,p)||!ptr(m,p.status+0x18,root))return false;
 if(wanted)root=wanted;
 if(!ptr(m,root,status)||!ptr(m,status+8,actor)||!belongs(m,base,p,actor)
 ||!ptr(m,actor+0x68,table)||!ptr(m,table+0x20,back)||back!=status
 ||!ptr(m,status+0x18,back)||back!=root||!ptr(m,root+0x58,entries)
 ||!read(m,root+0x60,count)||count<3||count>64)return false;
 if(!ptr(m,root,back)||back!=status||!ptr(m,root+0x58,back)||back!=entries
 ||!read(m,root+0x60,fresh_count)||fresh_count!=count||!still_current(m,base,p))return false;
 out={p.actor,root,entries,count};return true;
}
struct Necklace {A actor{},equip{},container{},entries{},entry{},cooldown{};std::uint32_t count{};};
inline bool necklace(auto& m,A base,const Player& p,A actor,Necklace& n){
 n={};
 if(!belongs(m,base,p,actor))return false;
 A table{},fresh{};n.actor=actor;
 if(!ptr(m,actor+0x68,table)||!ptr(m,table+0x38,n.equip)
 ||!type(m,n.equip,base,actor==p.actor?0x55bcc38:0x5b29178)
 ||!ptr(m,n.equip+8,fresh)||fresh!=actor||!ptr(m,n.equip+0x90,n.container)
 ||!ptr(m,n.container+8,n.entries)||!read(m,n.container+0x10,n.count)||n.count<1||n.count>64)return false;
 for(unsigned i=0;i<n.count;++i){
  A entry=n.entries+i*0xd0;std::uint16_t row{},slot{};std::int64_t quantity{};
  if(!read(m,entry+8,row))return false;
  if(row!=3659)continue;
  if(n.entry||!read(m,entry+0xc8,slot)||slot!=9||!read(m,entry+0x10,quantity)||quantity<=0)return false;
  n.entry=entry;n.cooldown=entry+0x28;
 }
 if(!n.entry)return false;
 std::uint32_t count{};
 return ptr(m,n.equip+0x90,fresh)&&fresh==n.container&&ptr(m,n.container+8,fresh)&&fresh==n.entries
 &&read(m,n.container+0x10,count)&&count==n.count&&belongs(m,base,p,actor);
}
}
