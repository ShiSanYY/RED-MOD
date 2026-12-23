#include "protection_policy.hpp"
#define NOMINMAX
#include <windows.h>
#include "safetyhook.hpp"
#include <cstdio>
#include <cstdlib>
using U=std::uintptr_t;
extern "C" unsigned death_fixture(U,U);
extern "C" void death_branch();
extern "C" U output_fixture(U,U,U,U);
void check(bool v){if(!v)std::abort();}
safetyhook::InlineHook* output_hook{};
U output_replacement(U actor,U result,U time,U fraction){
 auto returned=output_hook->call<U>(actor,result,time,fraction);
 if(actor==1){std::uint64_t full=100000;SIZE_T n{};check(WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(result),&full,8,&n)&&n==8);}
 return returned;
}
int main(){
 for(unsigned owned=0;owned<2;++owned)for(unsigned rain=0;rain<2;++rain){
  survival::Cooldown c{0,1,1800000,9000000};
  bool ok=survival::ready_necklace(owned,rain?3659:3661,c);
  check(ok==bool(owned&&rain));check(c.period==1800000);check(c.available==(ok?1u:0u));check(c.end==(ok?0u:9000000u));
 }
 for(auto c:{survival::Cooldown{0,0,1800000,1},survival::Cooldown{2,1,1800000,1},survival::Cooldown{0,1,0,1},survival::Cooldown{0,1,1000,1}})check(!survival::ready_necklace(true,3659,c));
 auto death=safetyhook::MidHook::create(reinterpret_cast<void*>(&death_branch),[](safetyhook::Context& c){c.rflags=survival::reject_death_flags(c.rflags,c.rcx==1);});check(death.has_value());
 auto out=safetyhook::InlineHook::create(&output_fixture,&output_replacement,safetyhook::InlineHook::StartDisabled);check(out.has_value());output_hook=&*out;check(bool(out->enable()));
 for(unsigned i=0;i<3000;++i){
  check(death_fixture(1,0)==42);check(death_fixture(2,0)==7);check(death_fixture(2,1)==42);
  std::uint64_t value{};std::uint16_t fraction{};
  check(output_fixture(1,reinterpret_cast<U>(&value),i,reinterpret_cast<U>(&fraction))==reinterpret_cast<U>(&value));check(value==100000&&fraction==19);
  output_fixture(2,reinterpret_cast<U>(&value),i,reinterpret_cast<U>(&fraction));check(value==i&&fraction==19);
 }
 out->reset();death->reset();check(death_fixture(1,0)==7);
 std::puts("15000 native branch/output calls passed; other actors, period preservation and invalid cooldown rejection passed. Not game validation.");
}
