#include <Windows.h>
#include <array>
#include <cstring>
#include <cstdio>
#include <cstdint>
#include <vector>
#include "native_abi11.h"
#include "game/mem.h"
#include "game/damage.h"
#include "game/farhook.h"
#include "game/damage_policy.h"
#include "core/paths.h"
#include "fixture_native.h"
using A=std::uintptr_t;
static unsigned calls{},failures{};static std::array<std::uint64_t,11> seen{};
static A expectedOutput{};
// This machine continuation uses stack offsets generated ONLY from the saved
// native body. It has no C++ function signature that could mirror the hook bug.
static void* makeContinuation(){
 std::vector<unsigned char> c;
 auto emit=[&](std::initializer_list<unsigned char> b){c.insert(c.end(),b);};
 auto absolute=[&](A v){const auto*b=reinterpret_cast<const unsigned char*>(&v);c.insert(c.end(),b,b+8);};
 emit({0x49,0xba});absolute(A(seen.data()));
 emit({0x49,0x89,0x0a,0x0f,0xb7,0xc2,0x49,0x89,0x42,0x08,0x4d,0x89,0x42,0x10,0x4d,0x89,0x4a,0x18});
 // Native fifth argument: full source pointer.
 emit({0x48,0x8b,0x44,0x24,0x28,0x49,0x89,0x42,0x20});
 for(unsigned i=0;i<5;++i){emit({0x0f,0xb6,0x44,0x24,native_flag_stack_offsets[i],0x49,0x89,0x42,static_cast<unsigned char>(40+i*8)});}
 emit({0x4c,0x8b,0x5c,0x24,native_output_stack_offset,0x4d,0x89,0x5a,0x50});
 emit({0x49,0xba});absolute(A(&calls));emit({0x41,0xff,0x02});
 emit({0x49,0xba});absolute(A(&expectedOutput));emit({0x4d,0x3b,0x1a,0x75,0x09,0x4d,0x89,0x0b,0xb8,0xa5,0,0,0,0xc3,0x31,0xc0,0xc3});
 auto* p=VirtualAlloc(nullptr,4096,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);if(!p)ExitProcess(41);memcpy(p,c.data(),c.size());FlushInstructionCache(GetCurrentProcess(),p,c.size());return p;
}
static void check(bool x,const char*n){std::printf("%s %s\n",x?"PASS":"FAIL",n);if(!x)++failures;}
static unsigned char*image;static void put(unsigned rva,const void*p,size_t n){unsigned lo=rva&~4095u,hi=(rva+unsigned(n)+4095u)&~4095u;if(!VirtualAlloc(image+lo,hi-lo,MEM_COMMIT,PAGE_EXECUTE_READWRITE))ExitProcess(40);std::memcpy(image+rva,p,n);}
static void pointer(unsigned rva,A value){put(rva,&value,8);}
static void word(unsigned char*b,unsigned off,std::uint32_t v){std::memcpy(b+off,&v,4);}static void ptr(unsigned char*b,unsigned off,A v){std::memcpy(b+off,&v,8);}
int main(){image=(unsigned char*)VirtualAlloc(nullptr,0x18000000,MEM_RESERVE,PAGE_NOACCESS);if(!image)return 2;fp::mem::SetTestGame(A(image),0x18000000);fp::Paths::Init(GetModuleHandleW(nullptr));put(0x17ae080,damage_native_entry,sizeof(damage_native_entry));
 // Original first 15 bytes preserve RBX/RBP/RSI and the native home slots.
 // The continuation is instrumented, not a claim of game damage execution.
 unsigned char tail[14]={0xff,0x25,0,0,0,0};A dest=A(makeContinuation());std::memcpy(tail+6,&dest,8);put(0x17ae080+35,tail,sizeof tail);
 // Move the absolute jump to +15 only after the original 35-byte guard passed:
 // Install first copies the independent native prologue. Change +15 in the
 // isolated fixture after install; no game thread or game image is involved.
 check(heilong::damage::Preflight(),"exact current native entry preflight");check(heilong::damage::Install(),"real farhook installs on native prologue");put(0x17ae080+15,tail,sizeof tail);
 std::array<unsigned char,0x300> root{},status{},actor{},table{},world{},manager{},user{},player{},pt{},clan{},rows{},rec{},ct{},defs{},def{};
 A base=A(image);auto p=[&](auto&x,unsigned off,A v){ptr(x.data(),off,v);};auto u=[&](auto&x,unsigned off,unsigned v){word(x.data(),off,v);};
 p(root,0,A(status.data()));p(status,0,base+0x558d868);p(status,8,A(actor.data()));p(status,0x18,A(root.data()));p(actor,0,base+0x5585c40);p(actor,0x68,A(table.data()));u(actor,0x60,0xb0000100);p(table,0x20,A(status.data()));pointer(0x6d69190,A(world.data()));p(world,0x30,A(manager.data()));p(manager,0,base+0x55b62c8);p(manager,0x58,A(user.data()));p(user,0,base+0x55b59f0);p(user,0xd8,A(player.data()));p(player,0,base+0x5585c40);p(player,0x68,A(pt.data()));p(pt,0x110,A(clan.data()));p(clan,0,base+0x55be900);p(clan,8,A(player.data()));p(clan,0x18,A(rows.data()));u(clan,0x20,1);p(rows,0,A(rec.data()));u(rec,0x50,0xb0000100);std::uint16_t index=3;std::memcpy(rec.data()+0x20,&index,2);pointer(0x6d69a48,A(ct.data()));u(ct,8,10);p(ct,0x58,A(defs.data()));p(defs,24,A(def.data()));u(def,0,1004233);
 using Fn=unsigned char(*)(A,std::uint16_t,std::uint64_t,std::int64_t,A,unsigned char,unsigned char,unsigned char,unsigned char,unsigned char,std::int64_t*);auto call=reinterpret_cast<Fn>(image+0x17ae080);std::int64_t out{};expectedOutput=A(&out);
 auto result=call(0x123456,0,0x123abc,-7,A(actor.data()),0x11,0x22,0x33,0x44,0x55,&out);check(result==0xa5&&out==-350&&calls==1,"qualified Wyvern HP multiplied exactly once with return preserved");check(seen==std::array<std::uint64_t,11>{0x123456,0,0x123abc,std::uint64_t(-350),A(actor.data()),0x11,0x22,0x33,0x44,0x55,A(&out)},"all eleven arguments and five stack-byte flags independently preserved");
 u(def,0,1000799);result=call(0xabcdef,0,99,-13,A(actor.data()),1,2,3,4,0,&out);check(out==-650&&result==0xa5&&calls==2,"Deepstar uses same multiplier and forwarding");u(def,0,1);call(2,0,3,-9,A(actor.data()),1,2,3,4,0,&out);check(out==-9&&calls==3,"human source remains unchanged");u(def,0,1004233);call(2,22,3,-9,A(actor.data()),1,2,3,4,0,&out);check(out==-9&&calls==4,"non-health status remains unchanged");call(2,0,3,9,A(actor.data()),1,2,3,4,0,&out);check(out==9&&calls==5,"healing unchanged");call(2,0,3,-9,0x5100000000ULL,1,2,3,4,0,&out);check(out==-9&&calls==6,"unreadable source fails closed and still forwards once");
 check(seen[9]==0 && seen[10]==A(&out),"zero fifth flag retains non-null native eleventh output pointer (real crash regression)");
 for(unsigned i=0;i<2000;++i)call(2,0,3,-1,A(actor.data()),1,2,3,4,0,&out);check(calls==2006&&out==-50,"2000 repeated calls preserve native forward count");result=call(0xabcdef,0x24,99,0x8c19,A(actor.data()),1,2,3,4,0,&out);check(result==0xa5&&out==0x8c19&&calls==2007,"actual crash status 0x24 and zero tenth argument preserve native output");fp::farhook::RemoveAll();check(std::memcmp(image+0x17ae080,damage_native_entry,15)==0,"native stolen bytes restored in isolated image");VirtualFree(image,0,MEM_RELEASE);std::printf("RESULT failures=%u\n",failures);return failures?1:0;}

