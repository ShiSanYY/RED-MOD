#define CORPSE_SEARCH_TEST
#include "../src/random_condition.cpp"
#include <cstdlib>
#include <array>
using corpse_search::A;
unsigned calls{};
void require(bool ok){if(!ok)std::abort();}
__declspec(noinline) A fixture(A a,A b,A c,A d,A e,A f,A g){
 ++calls;SetLastError(987);return (a^b^c^d^e^f^g)^0xabcde12345678900ULL;
}
struct alignas(16) Block{std::array<unsigned char,0x500> v{};A at(unsigned o=0){return A(v.data()+o);}template<class T>void put(unsigned o,T v0){std::memcpy(v.data()+o,&v0,sizeof(v0));}};
int main(){
 using namespace corpse_search;
 Block outer;
 Block world,manager,user,actor,table,controller,control,holder,slot,package,state,name;
 std::array<unsigned char,spec::word_bytes> words{};std::memcpy(words.data()+spec::marker_offset,spec::marker,16);
 A root=world.at();base=A(&root)-0x6d69190;
 world.put(0x30,manager.at());manager.put(0x58,user.at());user.put(0xd8,actor.at());actor.put(0x68,table.at());table.put(0x40,controller.at());
 controller.put(0xe8,control.at());control.put(0x88,holder.at());holder.put(0,base+0x55b5460);holder.put(8,actor.at());holder.put(0x88,slot.at());
 slot.put(0,package.at());slot.put(0x18,state.at());state.put(0x10,package.at());package.put(0x18,name.at());
 const char text[]="upperaction/1_pc/1_phm/basic_upper_interactive";name.put(0,A(text));
 package.put(0x110,A(words.data()));package.put(0x118,unsigned(spec::word_bytes));package.put(0x120,unsigned(spec::index_count));
 A token=A(words.data()+spec::marker_offset),wrapper=token;
 require(allowed(holder.at(),token,package.at()+0x20));require(!allowed(holder.at()+8,token,package.at()+0x20));require(!allowed(holder.at(),token+4,package.at()+0x20));
 unsigned why=99;require(allowed(holder.at(),token,package.at()+0x20,0,nullptr,&why)&&why==0);
 auto rejection=[&](unsigned expected){why=99;require(!allowed(holder.at(),token,package.at()+0x20,0,nullptr,&why)&&why==expected);};
 world.put(0x30,A(0));rejection(1);world.put(0x30,manager.at());
 control.put(0x88,holder.at()+8);rejection(2);control.put(0x88,holder.at());
 holder.put(0,A(0));rejection(3);holder.put(0,base+0x55b5460);
 holder.put(8,user.at());rejection(4);holder.put(8,actor.at());
 slot.put(0x18,A(0));rejection(5);slot.put(0x18,state.at());
 state.put(0x10,holder.at());rejection(6);state.put(0x10,package.at());
 name.put(0,A(0));rejection(7);name.put(0,A(text));
 char foreign[128]="upperaction/1_pc/1_phm/sword_upper";name.put(0,A(foreign));rejection(8);name.put(0,A(text));
 package.put(0x118,unsigned(spec::word_bytes+4));rejection(9);package.put(0x118,unsigned(spec::word_bytes));
 package.put(0x120,unsigned(spec::index_count+1));rejection(10);package.put(0x120,unsigned(spec::index_count));
 require(!allowed(holder.at(),token+4,package.at()+0x20,0,nullptr,&why)&&why==11);
 // Diagnose safely even when the optional source argument is invalid. No file
 // output touches the game directory; use a delete-on-close isolated host file.
 wchar_t tmp[MAX_PATH]{},file[MAX_PATH]{};require(GetTempPathW(MAX_PATH,tmp)&&GetTempFileNameW(tmp,L"FZ",0,file));
 log_file=CreateFileW(file,GENERIC_WRITE|GENERIC_READ,0,nullptr,CREATE_ALWAYS,FILE_ATTRIBUTE_TEMPORARY|FILE_FLAG_DELETE_ON_CLOSE,nullptr);
 require(log_file!=INVALID_HANDLE_VALUE);log_scope(holder.at(),token,3,0,8,1);
 LARGE_INTEGER length{};require(GetFileSizeEx(log_file,&length)&&length.QuadPart>0);auto saved=length.QuadPart;
 log_scope(holder.at(),token,package.at()+0x20,0,8,33);require(GetFileSizeEx(log_file,&length)&&length.QuadPart==saved);
 CloseHandle(log_file);log_file=INVALID_HANDLE_VALUE;
 // Replay the actual 0.2.1 failure: outer published package differs from
 // the running state package. The source must still equal the running state.
 slot.put(0,outer.at());require(allowed(holder.at(),token,package.at()+0x20));
 require(!allowed(holder.at(),token,outer.at()+0x20));
 state.put(0x10,outer.at());require(!allowed(holder.at(),token,package.at()+0x20));state.put(0x10,package.at());
 auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(&fixture),reinterpret_cast<void*>(&on_leaf),safetyhook::InlineHook::StartDisabled);
 require(bool(made));original=made->original<Leaf>();require(bool(made->enable()));
 volatile Leaf call=&fixture;
 unsigned native_data[4]={0x91,0,0,0};A native_wrapper=A(native_data);
 for(A i=1;i<=32;++i){
  native_data[0]=(i&1)?0x91:0x83;
  const unsigned before=calls;A result=call(i,A(&native_wrapper),0x123400000000ULL,4,0xff00000000000055ULL,6,0x890123456789ULL);
  const DWORD error=GetLastError();
  require(result==((i^A(&native_wrapper)^0x123400000000ULL^4^0xff00000000000055ULL^6^0x890123456789ULL)^0xabcde12345678900ULL));require(calls==before+1&&error==987);
 }
 const unsigned before=calls;unsigned pass=0,fail=0;
 for(unsigned i=0;i<256;++i){SetLastError(123);A result=call(holder.at(),A(&wrapper),package.at()+0x20,4,5,6,7);const DWORD error=GetLastError();require(result<=1&&error==123);pass+=result==0;fail+=result==1;}
 require(pass&&fail&&calls==before);
 require(call(holder.at()+8,A(&wrapper),package.at()+0x20,4,5,6,7)==1&&calls==before);
 package.put(0x120,unsigned(spec::index_count+1));require(call(holder.at(),A(&wrapper),package.at()+0x20,4,5,6,7)==1&&calls==before);
 require(bool(made->disable()));
 std::printf("PASS: 11 scope rejection reasons, bounded invalid-source diagnostics, real trampoline, 7 arguments, 32 forwards exactly once, 256 scoped draws (%u/%u), invalid owner/shape rejected\n",pass,fail);
}
