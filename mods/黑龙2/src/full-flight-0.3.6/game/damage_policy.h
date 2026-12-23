#pragma once
#include <cstdint>
#include <limits>
namespace heilong::damage {
using A=std::uintptr_t;
struct Qualification {A player{},clan{},record{},actor{},source{},definitions{},definition{};unsigned count{},character{};std::uint32_t actor_id{};std::uint16_t row{};};
inline bool pointer(A v){return v>=0x10000 && v<0x800000000000ULL;}
template<class M,class T>bool read(M&m,A p,T&v){return m.read(p,&v,sizeof(v));}
template<class M>bool ptr(M&m,A p,A&v){return read(m,p,v)&&pointer(v);}
template<class M>bool same(M&m,A p,A v){A x{};return read(m,p,x)&&x==v;}
template<class M>bool type(M&m,A p,A b,A r){A x{};return read(m,p,x)&&x==b+r;}
// Native health path +0x17ac4ce/+0x17ac4f5 reads source actor +0x60.
// Source context is the complete actor, not its resource root,
// with all owner/component/root links agreeing. No recursive participant guesses.
template<class M>bool qualify(M&m,A base,A source,Qualification& q,unsigned& reason){
 q={};reason=1;A status{},actor=source,table{},root{};
 if(!pointer(source)||!ptr(m,actor+0x68,table)||!ptr(m,table+0x20,status)||!same(m,status+8,actor)||!ptr(m,status+0x18,root)||!same(m,root,status))return false;
 A actor_vt{};if(!read(m,actor,actor_vt))return false;bool client=actor_vt==base+0x5585c40;bool server=actor_vt==base+0x5b1e2b0;
 if(!client&&!server)return false;
 if(!type(m,status,base,client?0x558d868:0x5b203f0))return false;
 reason=2;std::uint32_t entity{};if(!read(m,actor+0x60,entity)||(entity&0xf0000000u)!=0xb0000000u)return false;
 A world{},manager{},user{},player{},player_table{},clan{},records{};unsigned count{};
 if(!ptr(m,base+0x6d69190,world)||!ptr(m,world+0x30,manager)||!type(m,manager,base,0x55b62c8)||!ptr(m,manager+0x58,user)||!type(m,user,base,0x55b59f0)||!ptr(m,user+0xd8,player)||!type(m,player,base,0x5585c40)||!ptr(m,player+0x68,player_table)||!ptr(m,player_table+0x110,clan)||!type(m,clan,base,0x55be900)||!same(m,clan+8,player)||!ptr(m,clan+0x18,records)||!read(m,clan+0x20,count)||!count||count>128)return false;
 reason=3;A record{};for(unsigned i=0;i<count;++i){A entry{};std::uint32_t id{};if(!ptr(m,records+i*8,entry)||!read(m,entry+0x50,id))return false;if(id==entity){if(record)return false;record=entry;}}
 if(!record)return false;
 reason=4;std::uint16_t row{};A defs{},entries{},definition{};unsigned total{},character{};
 if(!read(m,record+0x20,row)||row==0xffff||!ptr(m,base+0x6d69a48,defs)||!read(m,defs+8,total)||!total||total>10000||row>=total||!ptr(m,defs+0x58,entries)||!ptr(m,entries+row*8,definition)||!read(m,definition,character)||character!=1000799)return false;
 reason=5;A current{};std::uint32_t fresh_id{};unsigned fresh_count{};
 std::uint16_t fresh_row{};unsigned fresh_character{};if(!read(m,record+0x20,fresh_row)||fresh_row!=row||!read(m,definition,fresh_character)||fresh_character!=character)return false;
 if(!same(m,base+0x6d69190,world)||!same(m,world+0x30,manager)||!same(m,manager+0x58,user)||!same(m,user+0xd8,player)||!same(m,player+0x68,player_table)||!same(m,player_table+0x110,clan)||!same(m,clan+0x18,records)||!read(m,clan+0x20,fresh_count)||fresh_count!=count||!read(m,record+0x50,fresh_id)||fresh_id!=entity||!same(m,root,status)||!same(m,status+8,actor)||!read(m,actor+0x60,fresh_id)||fresh_id!=entity||!same(m,actor+0x68,table)||!same(m,table+0x20,status)||!same(m,status+0x18,root)||!same(m,defs+0x58,entries)||!same(m,entries+row*8,definition))return false;
 q={player,clan,record,actor,source,entries,definition,count,character,entity,row};reason=0;return true;
}
inline bool scale(std::uint16_t status,std::int64_t delta,std::int64_t&out){
 out=delta;if(status!=0||delta>=0||delta<std::numeric_limits<std::int64_t>::min()/100)return false;out=delta*100;return true;
}
}
