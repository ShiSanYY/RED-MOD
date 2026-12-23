#include "observer_host.hpp"
#include "safetyhook.hpp"
#include "random_spec.hpp"
#include <atomic>
#include <cstdio>
#include <string>

namespace corpse_search {
using A=std::uintptr_t;
using Memory=meditation::observer_host::Memory;
using Leaf=A(*)(A,A,A,A,A,A,A);
Leaf original{};
safetyhook::InlineHook* hook{};
A base{};
std::atomic<unsigned> status{},draws{},failures{},rejects{};
HANDLE log_file=INVALID_HANDLE_VALUE;
template<class T> bool rd(Memory& m,A p,T& value){return m.read(p,&value,sizeof(value));}
bool ptr(Memory& m,A p,A& v){return rd(m,p,v)&&v>=0x10000;}
#include "loot_delivery.hpp"
void log(const char* event,unsigned value=0){
 if(log_file==INVALID_HANDLE_VALUE)return;
 char line[200]{};const int n=std::snprintf(line,sizeof(line),"%llu %s value=%u draws=%u rejected=%u\r\n",GetTickCount64(),event,value,draws.load(),rejects.load());
 if(n>0&&n<int(sizeof(line))){DWORD done{};WriteFile(log_file,line,DWORD(n),&done,nullptr);}
}
bool recognized(A wrapper,A& token,unsigned& kind){
 // The native leaf (360c06..360c09) already requires this wrapper and first
 // opcode to be readable. Reuse that contract for the common non-private path;
 // only opcode 83 needs the extra bounded marker read, avoiding two syscalls
 // for every unrelated AI/player condition.
 if(wrapper<0x10000)return false;
 std::memcpy(&token,reinterpret_cast<const void*>(wrapper),sizeof(token));
 if(token<0x10000)return false;
 unsigned opcode{};std::memcpy(&opcode,reinterpret_cast<const void*>(token),sizeof(opcode));
 if(opcode!=0x83)return false;
 Memory m;std::uint32_t data[4]{};
 if(!m.read(token,data,sizeof(data)))return false;
 for(kind=0;kind<3;++kind)if(std::memcmp(data,spec::markers[kind],sizeof(data))==0)return true;
 return false;
}
bool allowed(A holder,A token,A strings,unsigned kind=0,A* player=nullptr,unsigned* reason=nullptr){
 Memory m;A world{},manager{},user{},actor{},table{},controller{},control{},current{},owner{},vt{},slot{},package{},state{},name{},chars{},words{};
 unsigned size{},indices{};char text[128]{};
 auto fail=[&](unsigned code){if(reason)*reason=code;return false;};
 if(reason)*reason=0;
 if(!(kind<3&&ptr(m,base+0x6d69190,world)&&ptr(m,world+0x30,manager)&&ptr(m,manager+0x58,user)
  &&ptr(m,user+0xd8,actor)&&ptr(m,actor+0x68,table)&&ptr(m,table+0x40,controller)
  &&ptr(m,controller+0xe8,control)&&ptr(m,control+0x88,current)))return fail(1);
 if(current!=holder)return fail(2);
 if(!(ptr(m,holder,vt)&&vt==base+0x55b5460))return fail(3);
 if(!(ptr(m,holder+8,owner)&&owner==actor))return fail(4);
 if(!(ptr(m,holder+0x88,slot)&&ptr(m,slot,package)&&ptr(m,slot+0x18,state)))return fail(5);
 // The published outer package remains basic_upper during inspection. The
 // running state owns interactive; the native leaf's strings argument must
 // identify that same package (242d680 -> 360bf9). Do not authorize an arbitrary
 // source merely because its name/marker matches.
 if(!(ptr(m,state+0x10,package)&&strings==package+0x20))return fail(6);
 if(!(ptr(m,package+0x18,name)&&ptr(m,name,chars)&&m.read(chars,text,sizeof(text))&&std::memchr(text,0,sizeof(text))))return fail(7);
 if(std::strcmp(text,"upperaction/1_pc/1_phm/basic_upper_interactive"))return fail(8);
 if(!(ptr(m,package+0x110,words)&&rd(m,package+0x118,size)&&size==spec::word_bytes))return fail(9);
 if(!(rd(m,package+0x120,indices)&&indices==spec::index_count))return fail(10);
 if(token!=words+spec::marker_offset+16*kind)return fail(11);
 if(kind==2){
  A context{};unsigned key{};
  if(!ptr(m,slot+0x10,context)||!rd(m,context+24,key)||key!=spec::release_key)return fail(12);
 }
 if(player)*player=actor;return true;
}
void log_scope(A holder,A token,A strings,unsigned kind,unsigned reason,unsigned count){
 // Capture only the first 32 rejected private conditions. All diagnostic reads
 // remain bounded RPM reads; a guessed source can never authorize execution.
 if(log_file==INVALID_HANDLE_VALUE||count>32)return;
 log("scope_rejected_reason",reason);
 Memory m;A slot{},package{},state{},state_owner{},vt{},owner{};
 ptr(m,holder,vt);ptr(m,holder+8,owner);
 if(ptr(m,holder+0x88,slot)){ptr(m,slot,package);if(ptr(m,slot+0x18,state))ptr(m,state+0x10,state_owner);}
 char line[512]{};DWORD written{};
 int n=std::snprintf(line,sizeof(line),"scope kind=%u holder=%llx vt=%llx owner=%llx token=%llx strings=%llx package=%llx state_owner=%llx\r\n",kind,holder,vt,owner,token,strings,package,state_owner);
 if(n>0&&n<int(sizeof(line)))WriteFile(log_file,line,DWORD(n),&written,nullptr);
 for(unsigned i=0;i<2;++i){
  A p=i?(strings>=0x10020?strings-0x20:0):package,name{},chars{},words{};unsigned size{},indices{};char text[128]{};
  bool named=p&&ptr(m,p+0x18,name)&&ptr(m,name,chars)&&m.read(chars,text,sizeof(text))&&std::memchr(text,0,sizeof(text));
  if(!named)std::strcpy(text,"unreadable");
  for(char& ch:text)if(ch&&static_cast<unsigned char>(ch)<32)ch='?';
  if(p){ptr(m,p+0x110,words);rd(m,p+0x118,size);rd(m,p+0x120,indices);}
  n=std::snprintf(line,sizeof(line),"scope_%s name=%s package=%llx words=%llx bytes=%u indices=%u\r\n",i?"source_candidate":"published",text,p,words,size,indices);
  if(n>0&&n<int(sizeof(line)))WriteFile(log_file,line,DWORD(n),&written,nullptr);
 }
}
A on_leaf(A holder,A wrapper,A c,A d,A e,A f,A g) noexcept {
 const DWORD error=GetLastError();A token{},player{};unsigned kind{};
 if(!recognized(wrapper,token,kind)){SetLastError(error);return original(holder,wrapper,c,d,e,f,g);}
 unsigned reason{};
 if(!allowed(holder,token,c,kind,&player,&reason)){unsigned count=++rejects;log_scope(holder,token,c,kind,reason,count);SetLastError(error);return 1;}
 if(kind==1){
  LootTarget target{};const auto state=held_loot(player,target);
  remember(target,state==LootState::populated);
  log(state==LootState::populated?"body_has_items":state==LootState::empty?"body_confirmed_empty":"body_loot_state_unknown",target.target_id);
  SetLastError(error);return state==LootState::populated?0:1;
 }
 if(kind==2){
  AcquireSRWLockShared(&pending_lock);const bool has_pending=pending.target_id!=0;ReleaseSRWLockShared(&pending_lock);
  if(has_pending){
   unsigned why{};const bool queued=deliver(player,&why);
   log(queued?"get_up_loot_request_queued":"get_up_loot_delivery_refused",why);
  }
  SetLastError(error);return 1; // Side effect only; never interrupt the get-up animation.
 }
 unsigned random{};const bool ok=BCryptGenRandom(nullptr,reinterpret_cast<PUCHAR>(&random),sizeof(random),BCRYPT_USE_SYSTEM_PREFERRED_RNG)>=0;
 // 0 = pass, 1 = fail. Failed entropy takes the failure branch; phase two guarantees success.
 const unsigned result=ok?(random&1):1;
 ++draws;if(result)++failures;log(ok?"first_body_result":"entropy_failed_use_second_attempt",result);
 SetLastError(error);return result;
}
DWORD WINAPI worker(void*){
 status=1;
 wchar_t temp[32768]{},exe[32768]{};
 if(GetTempPathW(32768,temp)){
  std::wstring dir=temp;dir+=L"REDMOD-FanZhao";CreateDirectoryW(dir.c_str(),nullptr);
  std::wstring file=dir+L"\\FanZhao-"+std::to_wstring(GetCurrentProcessId())+L".log";
  log_file=CreateFileW(file.c_str(),FILE_APPEND_DATA,FILE_SHARE_READ|FILE_SHARE_WRITE,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
 }
 if(!GetModuleFileNameW(nullptr,exe,32768)){status=2;log("host_path_failed");return 1;}
 std::wstring filename=exe;filename=filename.substr(filename.find_last_of(L"\\/")+1);
 base=A(GetModuleHandleW(nullptr));Memory m;unsigned char code[sizeof(spec::entry)]{};
 if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
  ||!m.read(base+0x360be0,code,sizeof(code))||std::memcmp(code,spec::entry,sizeof(code))){status=2;log("unsupported_host_or_modified_entry");return 2;}
 for(const auto& guard:spec::native_guards){
  Memory check;unsigned char bytes[32]{};
  if(!check.read(base+guard.rva,bytes,sizeof(bytes))||std::memcmp(bytes,guard.bytes,sizeof(bytes))){status=2;log("native_request_entry_modified",guard.rva);return 2;}
 }
 request_api={reinterpret_cast<void(*)()>(base+0x143b260),reinterpret_cast<A(*)(A,unsigned,unsigned)>(base+0x143b2c0),
  reinterpret_cast<A(*)(A,unsigned)>(base+0x1439060),reinterpret_cast<void(*)(A,A,A,A)>(base+0x27745f0)};
 auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x360be0),reinterpret_cast<void*>(&on_leaf),safetyhook::InlineHook::StartDisabled);
 if(!made||made->original_bytes().size()>16){status=4;log("hook_prepare_failed");return 3;}
 HMODULE pin{};
 if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){status=4;return 4;}
 hook=new safetyhook::InlineHook(std::move(*made));original=hook->original<Leaf>();
 if(!hook->enable()){status=4;log("hook_enable_failed");return 5;}
 status=3;log("ready_0.2.3_build2976_get_up_loot");return 0;
}
}
extern "C" __declspec(dllexport) unsigned CorpseSearchStatus(){return corpse_search::status.load();}
#ifndef CORPSE_SEARCH_TEST
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
 if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);HANDLE t=CreateThread(nullptr,0,corpse_search::worker,nullptr,0,nullptr);if(t)CloseHandle(t);else corpse_search::status=4;}
 return TRUE;
}
#endif
