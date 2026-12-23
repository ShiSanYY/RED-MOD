// Execute the original 2976 cached HasLootItem helper in this isolated test process.
// The unfiltered cached paths do not call any external helper or game service.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
void require(bool v){if(!v)std::abort();}
template<class T>void put(unsigned char* b,unsigned o,T v){std::memcpy(b+o,&v,sizeof(v));}
int main(int argc,char** argv){
 require(argc==2);FILE* f=std::fopen(argv[1],"rb");require(f!=nullptr);std::array<unsigned char,736> bytes{};
 require(std::fread(bytes.data(),1,bytes.size(),f)==bytes.size());require(std::fgetc(f)==EOF);std::fclose(f);
 require(bytes[0]==0x48&&bytes[1]==0x89&&bytes[0x2b]==0x80&&bytes[0x2d]==0x6c);
 void* code=VirtualAlloc(nullptr,bytes.size(),MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);require(code!=nullptr);std::memcpy(code,bytes.data(),bytes.size());
 DWORD old{};require(VirtualProtect(code,bytes.size(),PAGE_EXECUTE_READ,&old));FlushInstructionCache(GetCurrentProcess(),code,bytes.size());
 using Native=unsigned char(*)(void*,unsigned char,void*);auto fn=reinterpret_cast<Native>(code);
 std::array<unsigned char,0x80> component{};std::array<unsigned char,128> items{};std::array<unsigned char,48> coins{};std::array<unsigned char,16> filter{};
 component[0x6c]=1;put(component.data(),0x58,std::uintptr_t(items.data()));put(component.data(),0x48,std::uintptr_t(coins.data()));
 unsigned cases=0;
 for(unsigned count=0;count<=2;++count)for(unsigned mask=0;mask<4;++mask)for(unsigned removed=0;removed<2;++removed){
  items.fill(0);put(component.data(),0x60,count);put(component.data(),0x50,0u);put(items.data(),0,mask);items[8]=static_cast<unsigned char>(removed);
  const bool expected=count>0&&(mask&1)&&!removed;require(bool(fn(component.data(),0,filter.data()))==expected);++cases;
 }
 put(component.data(),0x60,0u);
 for(unsigned count=0;count<=2;++count)for(unsigned mask=0;mask<4;++mask)for(std::int64_t amount=-1;amount<=2;++amount){
  coins.fill(0);put(component.data(),0x50,count);put(coins.data(),0,mask);put(coins.data(),0x10,amount);
  const bool expected=count>0&&(mask&1)&&amount>0;require(bool(fn(component.data(),0,filter.data()))==expected);++cases;
 }
 VirtualFree(code,0,MEM_RELEASE);std::printf("PASS %u original-native cached item/currency cases; no game process accessed\n",cases);
}
