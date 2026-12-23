#include <windows.h>
#include "safetyhook.hpp"
#include <cassert>
#include <cstring>
#include <cstdio>
void replacement(){}
int main(){
 constexpr unsigned char prefixes[][24]={
  {0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x10,0x48,0x89,0x7c,0x24,0x20,0x55,0x41,0x54,0x41,0x55,0x41,0x56,0x41,0x57},
  {0x48,0x89,0x5c,0x24,0x10,0x55,0x56,0x57,0x41,0x56,0x41,0x57,0x48,0x81,0xec,0x80,0,0,0,0x48,0x8b,0xf8,0x90,0x90}};
 for(auto& bytes:prefixes){
  auto p=VirtualAlloc(nullptr,4096,MEM_RESERVE|MEM_COMMIT,PAGE_EXECUTE_READWRITE);assert(p);
  std::memset(p,0x90,4096);std::memcpy(p,bytes,sizeof(bytes));FlushInstructionCache(GetCurrentProcess(),p,4096);
  {auto h=safetyhook::InlineHook::create(p,(void*)&replacement,safetyhook::InlineHook::StartDisabled);assert(h);assert(h->enable());assert(std::memcmp(p,bytes,5)!=0);assert(h->disable());assert(std::memcmp(p,bytes,sizeof(bytes))==0);}
  VirtualFree(p,0,MEM_RELEASE);
 }
 std::puts("PASS: both hand-entry hooks install and restore in isolated executable buffers; no game calls");
}
