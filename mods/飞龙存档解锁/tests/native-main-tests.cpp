#include <windows.h>
#include <fstream>
#include <vector>
#include <iostream>
#include <cstring>
// Execute only copied native instructions in this project's isolated process.
// Synthetic input replaces the surrounding game's objects; this is not a game summon test.
int wmain(int argc,wchar_t**argv){if(argc!=2)return 2;std::ifstream file(argv[1],std::ios::binary);std::vector<unsigned char> input((std::istreambuf_iterator<char>(file)),{});if(input.size()!=51)return 3;
 auto execute=[&](const std::vector<unsigned char>&code,void*record,void*state,unsigned owner)->void*{
  auto mem=VirtualAlloc(nullptr,code.size(),MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);if(!mem)throw 1;memcpy(mem,code.data(),code.size());DWORD old;if(!VirtualProtect(mem,code.size(),PAGE_EXECUTE_READ,&old))throw 2;FlushInstructionCache(GetCurrentProcess(),mem,code.size());
  using Function=void*(*)(void*,void*,unsigned);auto result=reinterpret_cast<Function>(mem)(record,state,owner);VirtualFree(mem,0,MEM_RELEASE);return result;
 };
 unsigned char record[0x100]{},state[0x200]{};std::vector<unsigned char> getter(input.begin(),input.begin()+8);
 if(execute(getter,record,state,1)!=record+0xec)return 4;
 unsigned checks=1;
 for(unsigned entry:{0u,12u})for(unsigned main:{0u,1u})for(unsigned assigned:{0u,1u}){
  memset(record,0,sizeof(record));memset(state,0,sizeof(state));record[0xec]=main;record[0xf0]=1;memcpy(record+0x38,&assigned,4);unsigned short unset=0xffff;memcpy(state+0x1b8,&unset,2);
  // Preserve Win64 nonvolatile registers, set the native slice's inputs, then enter its two original branches.
  std::vector<unsigned char> code={0x53,0x55,0x41,0x57,0x49,0x89,0xcf,0x48,0x89,0xd5,0x44,0x89,0xc3,0xeb,(unsigned char)entry};code.insert(code.end(),input.begin()+8,input.end());
  const unsigned char tail[]={0x31,0xc0,0x41,0x5f,0x5d,0x5b,0xc3};code.insert(code.end(),std::begin(tail),std::end(tail));execute(code,record,state,7);
  const bool assignedByNative=main||(entry==12&&assigned);unsigned short owner;memcpy(&owner,state+0x1b8,2);
  if(owner!=(assignedByNative?7:0xffff)||state[0x14c]!=(assignedByNative?1:0))return 5;++checks;
 }
 std::cout<<"PASS actual native main-mount getter and both owner assignment branches; CHECKS "<<checks<<"; synthetic surroundings; game summon unverified\n";return 0;
}
