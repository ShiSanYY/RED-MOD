#include "safetyhook.hpp"
#include "prepare_hook.hpp"
#include <windows.h>
#include <cstdio>
#include <cstring>
int main(){
 auto p=static_cast<unsigned char*>(VirtualAlloc(reinterpret_cast<void*>(0x141710000ULL),65536,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE));
 if(!p)return 10;
 const unsigned char code[]={0x48,0x89,0x5c,0x24,0x8,0x48,0x89,0x74,0x24,0x10,0x57,0x48,0x83,0xec,0x20,0xc3};
 std::memcpy(p+0x8140,code,sizeof code);
 survival::PreparationStatus status;
 auto h=survival::prepare_exact<safetyhook::MidHook>(p+0x8140,code,5,[&]{return safetyhook::MidHook::create(p+0x8140,[](safetyhook::Context&){},safetyhook::MidHook::StartDisabled);},status,1);
 if(!h){std::printf("create_error=%u\n",status.error.load());return 11;}
 if(std::memcmp(p+0x8140,code,sizeof code)||status.attempt!=1)return 13;
 std::printf("original_bytes=%zu\n",h->original_bytes().size());
 return h->original_bytes().size()==5?0:12;
}
