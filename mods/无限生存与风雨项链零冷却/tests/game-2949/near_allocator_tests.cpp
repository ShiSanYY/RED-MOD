#include "safetyhook.hpp"
#include <windows.h>
#include <cstdio>
int main(){
 constexpr uintptr_t base=0x180000000ULL,gran=65536;
 // Two adjacent free slots behind the target, surrounded by owned reservations.
 for(unsigned i=0;i<32;++i)if(i!=14&&i!=15)
  if(!VirtualAlloc(reinterpret_cast<void*>(base+i*gran),gran,MEM_RESERVE,PAGE_NOACCESS))return 20;
 auto allocator=safetyhook::Allocator::global();
 auto allocation=allocator->allocate_near({reinterpret_cast<uint8_t*>(base+18*gran)},70000,5*gran);
 if(!allocation){std::puts("FAILED: missed a sufficiently large free region behind target");return 21;}
 if(reinterpret_cast<uintptr_t>(allocation->data())!=base+14*gran)return 22;
 std::puts("PASS: near allocation uses the full free region, not its last allocation slot.");
 return 0;
}
