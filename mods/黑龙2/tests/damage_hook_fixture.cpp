#include <Windows.h>
#include <array>
#include <cstring>
#include <cstdio>
#include <cstdint>
#include "game/mem.h"
#include "game/damage.h"
#include "game/farhook.h"
#include "game/damage_policy.h"
#include "core/paths.h"
#include "fixture_native.h"
using A=std::uintptr_t;
static unsigned calls{},failures{};static std::array<std::uint64_t,10> seen{};
static unsigned char continuation(A owner,std::uint16_t status,std::uint64_t basis,std::int64_t amount,A source,unsigned char a,unsigned char b,unsigned char c,unsigned char d,std::int64_t*out){++calls;seen={owner,status,basis,std::uint64_t(amount),source,a,b,c,d,A(out)};*out=amount;return 0xa5;}
static void check(bool x,const char*n){std::printf("%s %s\n",x?"PASS":"FAIL",n);if(!x)++failures;}
static unsigned char*image;static void put(unsigned rva,const void*p,size_t n){unsigned lo=rva&~4095u,hi=(rva+unsigned(n)+4095u)&~4095u;if(!VirtualAlloc(image+lo,hi-lo,MEM_COMMIT,PAGE_EXECUTE_READWRITE))ExitProcess(40);std::memcpy(image+rva,p,n);}
static void pointer(unsigned rva,A value){put(rva,&value,8);}
static void word(unsigned char*b,unsigned off,std::uint32_t v){std::memcpy(b+off,&v,4);}static void ptr(unsigned char*b,unsigned off,A v){std::memcpy(b+off,&v,8);}
int main(){image=(unsigned char*)VirtualAlloc(nullptr,0x18000000,MEM_RESERVE,PAGE_NOACCESS);if(!image)return 2;fp::mem::SetTestGame(A(image),0x18000000);fp::Paths::Init(GetModuleHandleW(nullptr));put(0x17ae080,damage_native_entry,sizeof(damage_native_entry));
 // Original first 15 bytes preserve RBX/RBP/RSI and the native home slots.
 // The continuation is instrumented, not a claim of game damage execution.
 unsigned char tail[14]={0xff,0x25,0,0,0,0};A dest=A(&continuation);std::memcpy(tail+6,&dest,8);put(0x17ae080+35,tail,sizeof tail);
 // Move the absolute jump to +15 only after the original 35-byte guard passed:
 // Install first copies the independent native prologue. Change +15 in the
 // isolated fixture after install; no game thread or game image is involved.
 check(heilong::damage::Preflight(),"exact current native entry preflight");check(heilong::damage::Install(),"real farhook installs on native prologue");put(0x17ae080+15,tail,sizeof tail);
 std::array<unsigned char,0x300> root{},status{},actor{},table{},world{},manager{},user{},player{},pt{},clan{},rows{},rec{},ct{},defs{},def{};
 A base=A(image);auto p=[&](auto&x,unsigned off,A v){ptr(x.data(),off,v);};auto u=[&](auto&x,unsigned off,unsigned v){word(x.data(),off,v);};
 p(root,0,A(status.data()));p(status,0,base+0x558d868);p(status,8,A(actor.data()));p(status,0x18,A(root.data()));p(actor,0,base+0x5585c40);p(actor,0x68,A(table.data()));u(actor,0x60,0xb0000100);p(table,0x20,A(status.data()));pointer(0x6d69190,A(world.data()));p(world,0x30,A(manager.data()));p(manager,0,base+0x55b62c8);p(manager,0x58,A(user.data()));p(user,0,base+0x55b59f0);p(user,0xd8,A(player.data()));p(player,0,base+0x5585c40);p(player,0x68,A(pt.data()));p(pt,0x110,A(clan.data()));p(clan,0,base+0x55be900);p(clan,8,A(player.data()));p(clan,0x18,A(rows.data()));u(clan,0x20,1);p(rows,0,A(rec.data()));u(rec,0x50,0xb0000100);std::uint16_t index=3;std::memcpy(rec.data()+0x20,&index,2);pointer(0x6d69a48,A(ct.data()));u(ct,8,10);p(ct,0x58,A(defs.data()));p(defs,24,A(def.data()));u(def,0,1004233);
 using Fn=unsigned char(*)(A,std::uint16_t,std::uint64_t,std::int64_t,A,unsigned char,unsigned char,unsigned char,unsigned char,std::int64_t*);auto call=reinterpret_cast<Fn>(image+0x17ae080);std::int64_t out{};
 auto result=call(0x123456,0,0x123abc,-7,A(root.data()),0x11,0x22,0x33,0x44,&out);check(result==0xa5&&out==-350&&calls==1,"qualified Wyvern HP multiplied exactly once with return preserved");check(seen==std::array<std::uint64_t,10>{0x123456,0,0x123abc,std::uint64_t(-350),A(root.data()),0x11,0x22,0x33,0x44,A(&out)},"all ten arguments and four stack-byte flags preserved");
 u(def,0,1000799);result=call(0xabcdef,0,99,-13,A(root.data()),1,2,3,4,&out);check(out==-650&&result==0xa5&&calls==2,"Deepstar uses same multiplier and forwarding");u(def,0,1);call(2,0,3,-9,A(root.data()),1,2,3,4,&out);check(out==-9&&calls==3,"human source remains unchanged");u(def,0,1004233);call(2,22,3,-9,A(root.data()),1,2,3,4,&out);check(out==-9&&calls==4,"non-health status remains unchanged");call(2,0,3,9,A(root.data()),1,2,3,4,&out);check(out==9&&calls==5,"healing unchanged");call(2,0,3,-9,0x5100000000ULL,1,2,3,4,&out);check(out==-9&&calls==6,"unreadable source fails closed and still forwards once");
 for(unsigned i=0;i<2000;++i)call(2,0,3,-1,A(root.data()),1,2,3,4,&out);check(calls==2006&&out==-50,"2000 repeated calls preserve native forward count");fp::farhook::RemoveAll();check(std::memcmp(image+0x17ae080,damage_native_entry,15)==0,"native stolen bytes restored in isolated image");VirtualFree(image,0,MEM_RELEASE);std::printf("RESULT failures=%u\n",failures);return failures?1:0;}
