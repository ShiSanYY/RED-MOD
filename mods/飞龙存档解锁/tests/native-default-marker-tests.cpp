#include <windows.h>
#include <fstream>
#include <vector>
#include <iostream>
#include <cstring>
struct Reader {void** table;unsigned reads=0;unsigned cursor=0;unsigned char bytes[16];};
bool ReadBytes(Reader* r,void* out,unsigned size){if(r->cursor+size>sizeof(r->bytes))return false;if(out)memcpy(out,r->bytes+r->cursor,size);r->cursor+=size;++r->reads;return true;}
int wmain(int argc,wchar_t**argv){if(argc!=2)return 2;std::ifstream file(argv[1],std::ios::binary);std::vector<char> code((std::istreambuf_iterator<char>(file)),{});if(code.size()!=854)return 3;
 auto mem=VirtualAlloc(nullptr,code.size(),MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);if(!mem)return 4;memcpy(mem,code.data(),code.size());DWORD old;if(!VirtualProtect(mem,code.size(),PAGE_EXECUTE_READ,&old))return 5;FlushInstructionCache(GetCurrentProcess(),mem,code.size());
 using Native=void(*)(void*,Reader*,void*,void*);auto native=reinterpret_cast<Native>(mem);void* table[6]{};table[3]=reinterpret_cast<void*>(&ReadBytes);
 unsigned char schema[0x88]{};unsigned version=15;memcpy(schema+0x84,&version,4);unsigned char field[24]{};field[6]=6;
 Reader reader{};reader.table=table;memset(reader.bytes,1,6);reader.bytes[6]=0xc4;reader.bytes[7]=9;
 for(unsigned i=0;i<6;++i)native(schema,&reader,field,nullptr);
 bool passed=reader.reads==6&&reader.cursor==6&&reader.bytes[reader.cursor]==0xc4;
 VirtualFree(mem,0,MEM_RELEASE);std::cout<<(passed?"PASS":"FAIL")<<" actual copied native reader consumes six default markers before HP; isolated project process\n";return passed?0:1;
}
