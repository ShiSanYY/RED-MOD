#include "observer_host.hpp"
#include "scope.hpp"
#include "mapping.hpp"
#include "record_slots.hpp"
#include "hand_scope.hpp"
#include "registry_reader.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <array>
#include <mutex>
#include <cstdio>
#include <cwchar>
#include <cstring>
using A=std::uintptr_t;
using meditation::observer_host::Memory;
namespace {
A base{};safetyhook::InlineHook *merge_hook{},*copy_hook{},*unlink_hook{},*attach_hook{};
safetyhook::InlineHook *hand_hook{},*path_hook{};
std::atomic<unsigned> hand_swaps{};
std::atomic<unsigned> hand_events{},hand_attempts{};
std::atomic<unsigned> status{},swaps{},unlinks{},misses{},rejects{},probe_checks{},probe_hits{},attaches{};
std::atomic<bool> ready{};
std::mutex cache_mutex;
A cached_root{},cached_array{};unsigned cached_count{};ULONGLONG cache_scan_time{};
std::array<A,bijiaonei::pairs.size()> targets{};
constexpr A sentinel_rva=0x6a65940;
template<class T> bool rd(Memory& m,A p,T& value){return m.read(p,&value,sizeof(value));}
bool text(Memory& m,A wrapper,char* out,size_t cap){A p{};unsigned n{};if(!rd(m,wrapper,p)||!rd(m,wrapper+8,n)||!n||n>=cap||!m.read(p,out,n))return false;out[n]=0;return true;}
void log(const char* msg){auto f=CreateFileW(L"E:\\RED MOD\\mods\\比吉奥内模型替换\\research\\actor-runtime\\runtime.log",FILE_APPEND_DATA,FILE_SHARE_READ|FILE_SHARE_WRITE,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);if(f==INVALID_HANDLE_VALUE)return;char line[640];std::snprintf(line,sizeof(line),"pid=%lu %s\r\n",GetCurrentProcessId(),msg);DWORD n;WriteFile(f,line,DWORD(std::strlen(line)),&n,nullptr);CloseHandle(f);}
void appearance(A node,char (&out)[512]){Memory m;A w{};if(!rd(m,node+0x18,w)||!text(m,w,out,sizeof(out)))out[0]=0;}
bool stack_record(A p){ULONG_PTR lo{},hi{};GetCurrentThreadStackLimits(&lo,&hi);return lo<=p&&p<=hi-0x78;}
void assign(A dst,A wrapper){reinterpret_cast<void(*)(A,A)>(base+0x47b6e0)(dst,reinterpret_cast<A>(&wrapper));}
// Registry owns the cached wrappers. Revalidate their names before use, and
// rebuild after registry/root-array changes. No fabricated resource objects.
A resolve(unsigned index){
 std::scoped_lock lock(cache_mutex);Memory m;A root{},array{};unsigned count{};
 if(!rd(m,base+0x6c8cf10,root)||!rd(m,root+0x54,count)||!rd(m,root+0x68,array)||!count||count>20000)return 0;
 if(root!=cached_root||array!=cached_array||count!=cached_count||(!targets[index]&&GetTickCount64()-cache_scan_time>=1000)){
  targets.fill(0);unsigned found=0;
  for(unsigned i=0;i<count;++i){Memory e;A entry{},key{};char prefix[5]{},name[128]{};
   if(!rd(e,array+8*i,entry)||!bijiaonei::registry_key(e,entry,key)||!e.read(key+0x18,prefix,sizeof(prefix))||std::memcmp(prefix,"bjan_",5))continue;
   if(!bijiaonei::prefab_name(e,key,name,sizeof(name)))continue;
   for(unsigned j=0;j<bijiaonei::pairs.size();++j)if(bijiaonei::pairs[j].target==name){
    targets[j]=key;++found;break;
   }
  }
  Memory check;A root_now{},array_now{};unsigned count_now{};
  if(!rd(check,base+0x6c8cf10,root_now)||root_now!=root||!rd(check,root+0x68,array_now)||array_now!=array||!rd(check,root+0x54,count_now)||count_now!=count){targets.fill(0);cached_root=0;return 0;}
  cached_root=root;cached_array=array;cached_count=count;cache_scan_time=GetTickCount64();
  char line[128];std::snprintf(line,sizeof(line),"resource registry: %u/%zu private prefabs; count=%u",found,bijiaonei::pairs.size(),count);log(line);
 }
 A target=targets[index];char name[128]{};Memory t;
 if(!target||!bijiaonei::prefab_name(t,target,name,sizeof(name))||bijiaonei::pairs[index].target!=name){targets[index]=0;return 0;}
 return target;
}
int source_index(A wrapper){Memory m;char name[128]{};if(!bijiaonei::prefab_name(m,wrapper,name,sizeof(name)))return -1;for(unsigned i=0;i<bijiaonei::pairs.size();++i)if(bijiaonei::pairs[i].source==name)return int(i);return -1;}
A on_merge(A node,A a2,A a3,A a4){char path[512]{};appearance(node,path);bijiaonei::Scope scope(path);return merge_hook->call<A>(node,a2,a3,a4);}
A on_copy(A dst,A src){
 if(!ready)return copy_hook->call<A>(dst,src);
 if(bijiaonei::current_scope==bijiaonei::Character::unknown){
  if(stack_record(src)&&++probe_checks<=200000){
   Memory probe;A candidate{};if(rd(probe,src,candidate)){
    int candidate_index=source_index(candidate);
    if(candidate_index>=0&&++probe_hits<=80){char line[256];
     A caller=(A)__builtin_return_address(0);
     std::snprintf(line,sizeof(line),"PROBE unknown source=%s caller_rva=%llx thread=%lu",
      bijiaonei::pairs[unsigned(candidate_index)].source.data(),
      (unsigned long long)(caller-base),GetCurrentThreadId());log(line);
    }
   }
  }
  return copy_hook->call<A>(dst,src);
 }
 Memory m;A original{};if(!rd(m,src,original))return copy_hook->call<A>(dst,src);
 int index=source_index(original);if(index<0)return copy_hook->call<A>(dst,src);
 if(!stack_record(src)){++rejects;return copy_hook->call<A>(dst,src);}
 A target=resolve(unsigned(index));if(!target){++misses;return copy_hook->call<A>(dst,src);}
 // Engine assignment balances both refs. The following original move empties
 // this stack record normally; no persistent equipment authority is written.
 assign(src,target);
 unsigned n=++swaps;if(n<=30){char s[320];std::snprintf(s,sizeof(s),"SWAP char=%u source=%s target=%s",unsigned(bijiaonei::current_scope),bijiaonei::pairs[index].source.data(),bijiaonei::pairs[index].target.data());log(s);}
 return copy_hook->call<A>(dst,src);
}
struct Borrow {A slot{},original{},target{},held{};};
struct BorrowedRecords {
 std::array<Borrow,128> changes{};unsigned used{};
 void map(A list,size_t stride){
  Memory m;
  bijiaonei::record_slots(list,stride,[&](A p,void* out,size_t size){return m.read(p,out,size);},[&](A slot){
   if(used==changes.size())return;
   for(unsigned j=0;j<used;++j)if(changes[j].slot==slot)return;
   Memory e;A original{};if(!rd(e,slot,original))return;
   int index=source_index(original);if(index<0)return;A target=resolve(unsigned(index));if(!target)return;
   MEMORY_BASIC_INFORMATION info{};if(!VirtualQuery((void*)slot,&info,sizeof(info))||info.State!=MEM_COMMIT||(info.Protect&(PAGE_GUARD|PAGE_NOACCESS))||!(info.Protect&(PAGE_READWRITE|PAGE_WRITECOPY|PAGE_EXECUTE_READWRITE|PAGE_EXECUTE_WRITECOPY)))return;
   auto& b=changes[used++];b={slot,original,target,base+sentinel_rva};assign((A)&b.held,target);std::memcpy((void*)slot,&target,8);
  });
 }
 ~BorrowedRecords(){
  for(unsigned i=used;i>0;--i){auto& b=changes[i-1];Memory m;A now{};if(rd(m,b.slot,now)&&now==b.target)std::memcpy((void*)b.slot,&b.original,8);else log("input changed during original call; original-list restore skipped");assign((A)&b.held,base+sentinel_rva);}
 }
};
unsigned temporary_count(A node){Memory m;unsigned count{};return rd(m,node+0x198,count)&&count<=128?count:~0u;}
A on_attach(A node,A list){
 char path[512]{};appearance(node,path);auto who=bijiaonei::classify(path);
 if(!ready||who==bijiaonei::Character::unknown)return attach_hook->call<A>(node,list);
 // Substitute BEFORE conditional resolution / mesh realization. Changing a later
 // move would change bookkeeping after the original mesh has already been built.
 BorrowedRecords borrowed;borrowed.map(list,0x70);
 unsigned before=temporary_count(node);A result=attach_hook->call<A>(node,list);
 if(borrowed.used){unsigned n=++attaches;if(n<=80){char line[192];std::snprintf(line,sizeof(line),"ATTACH char=%u mapped=%u node=%llx temporary=%u->%u",unsigned(who),borrowed.used,(unsigned long long)node,before,temporary_count(node));log(line);}}
 return result;
}
A on_unlink(A node,A a2,A a3,A a4){
 char path[512]{};appearance(node,path);bijiaonei::Scope scope(path);
 if(!ready||bijiaonei::current_scope==bijiaonei::Character::unknown)return unlink_hook->call<A>(node,a2,a3,a4);
 BorrowedRecords borrowed;borrowed.map(a2,0x10);borrowed.map(a3,0x70);
 unsigned before=temporary_count(node);A result=unlink_hook->call<A>(node,a2,a3,a4);
 if(borrowed.used){unsigned n=++unlinks;if(n<=80){char line[192];std::snprintf(line,sizeof(line),"UNLINK char=%u mapped=%u node=%llx temporary=%u->%u",unsigned(bijiaonei::current_scope),borrowed.used,(unsigned long long)node,before,temporary_count(node));log(line);}}
 return result;
}
A on_hand_load(A event,A result,A data,A extra,A context){
 Memory m;A node=bijiaonei::event_appearance_node(context,[&](A p,void* out,size_t size){return m.read(p,out,size);});
 char path[512]{};if(node)appearance(node,path);
 bijiaonei::HandScope scope(bijiaonei::classify(path));
 if(++hand_events<=40){char line[128];std::snprintf(line,sizeof(line),"HAND_EVENT char=%u node=%llx",unsigned(bijiaonei::hand_character),(unsigned long long)node);log(line);}
 return hand_hook->call<A>(event,result,data,extra,context);
}
A on_prefab_path(A manager,A key_slot,A output){
 A caller=(A)__builtin_return_address(0)-base;
 if(!ready||!bijiaonei::hand_path_allowed(bijiaonei::hand_character,caller))return path_hook->call<A>(manager,key_slot,output);
 Memory m;A original{};if(!rd(m,key_slot,original))return path_hook->call<A>(manager,key_slot,output);
 int index=source_index(original);if(index<0)return path_hook->call<A>(manager,key_slot,output);
 unsigned attempt=++hand_attempts;
 A target=resolve(unsigned(index));if(!target){if(attempt<=40)log("HAND_PATH private key missing");return path_hook->call<A>(manager,key_slot,output);}
 // Resolve a private prefab path before the asynchronous scene request exists.
 // Native assignment pins the borrowed registry key; never modify the item row.
 A held=base+sentinel_rva;assign((A)&held,target);
 A result=path_hook->call<A>(manager,(A)&held,output);
 assign((A)&held,base+sentinel_rva);
 if(!(result&0xff)){if(attempt<=40)log("HAND_PATH private lookup failed; native fallback");return path_hook->call<A>(manager,key_slot,output);}
 if(++hand_swaps<=80){char line[256];std::snprintf(line,sizeof(line),"HAND_PATH char=%u source=%s target=%s",unsigned(bijiaonei::hand_character),bijiaonei::pairs[index].source.data(),bijiaonei::pairs[index].target.data());log(line);}
 return result;
}
DWORD WINAPI start(void*){
 wchar_t path[32768]{};GetModuleFileNameW(nullptr,path,32768);auto leaf=std::wcsrchr(path,L'\\');
 if(!leaf||_wcsicmp(leaf+1,L"CrimsonDesert.exe")||!meditation::observer_host::supported_file(path)){status=3;return 3;}
 base=(A)GetModuleHandleW(nullptr);
 constexpr unsigned char cp[]={0x48,0x89,0x5c,0x24,0x18,0x48,0x89,0x6c,0x24,0x20,0x48,0x89,0x4c,0x24,0x08};
 constexpr unsigned char mg[]={0x48,0x89,0x54,0x24,0x10,0x55,0x53,0x56,0x57,0x41,0x54,0x41,0x55,0x41,0x56};
 constexpr unsigned char un[]={0x48,0x89,0x5c,0x24,0x10,0x4c,0x89,0x4c,0x24,0x20,0x4c,0x89,0x44,0x24,0x18};
 constexpr unsigned char at[]={0x48,0x89,0x5c,0x24,0x20,0x48,0x89,0x4c,0x24,0x08,0x55,0x56,0x57,0x41,0x54};
 constexpr unsigned char as[]={0x48,0x89,0x5c,0x24,0x10,0x57,0x48,0x83,0xec,0x20};
 constexpr unsigned char hl[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x10,0x48,0x89,0x7c,0x24,0x20};
 constexpr unsigned char pr[]={0x48,0x89,0x5c,0x24,0x10,0x55,0x56,0x57,0x41,0x56,0x41,0x57,0x48,0x81,0xec};
 for(auto pair:{std::pair<A,const unsigned char*>(0x6c4410,hl),{0x109a8ba0,pr}}){Memory m;unsigned char b[15]{};if(!m.read(base+pair.first,b,15)||std::memcmp(b,pair.second,15)){status=4;log("hand path signature mismatch; no hooks installed");return 4;}}
 for(auto pair:{std::pair<A,const unsigned char*>(0x475a50,cp),{0x2c85d90,mg},{0x2c7dc00,un},{0x47b6e0,as},{0x2c7eca0,at}}){Memory m;unsigned char b[15]{};size_t size=pair.first==0x47b6e0?10:15;if(!m.read(base+pair.first,b,size)||std::memcmp(b,pair.second,size)){status=4;log("code signature mismatch; no hooks installed");return 4;}}
 auto mg_h=safetyhook::InlineHook::create((void*)(base+0x2c85d90),(void*)&on_merge,safetyhook::InlineHook::StartDisabled);
 auto cp_h=safetyhook::InlineHook::create((void*)(base+0x475a50),(void*)&on_copy,safetyhook::InlineHook::StartDisabled);
 auto un_h=safetyhook::InlineHook::create((void*)(base+0x2c7dc00),(void*)&on_unlink,safetyhook::InlineHook::StartDisabled);
 auto at_h=safetyhook::InlineHook::create((void*)(base+0x2c7eca0),(void*)&on_attach,safetyhook::InlineHook::StartDisabled);
 auto hl_h=safetyhook::InlineHook::create((void*)(base+0x6c4410),(void*)&on_hand_load,safetyhook::InlineHook::StartDisabled);
 auto pr_h=safetyhook::InlineHook::create((void*)(base+0x109a8ba0),(void*)&on_prefab_path,safetyhook::InlineHook::StartDisabled);
 if(!mg_h||!cp_h||!un_h||!at_h||!hl_h||!pr_h){status=5;log("hook preparation failed; replacement disabled");return 5;}
 merge_hook=new safetyhook::InlineHook(std::move(*mg_h));copy_hook=new safetyhook::InlineHook(std::move(*cp_h));unlink_hook=new safetyhook::InlineHook(std::move(*un_h));
 attach_hook=new safetyhook::InlineHook(std::move(*at_h));
 hand_hook=new safetyhook::InlineHook(std::move(*hl_h));path_hook=new safetyhook::InlineHook(std::move(*pr_h));
 if(!hand_hook->enable()||!path_hook->enable()){status=5;log("hand path hook enable failed; replacement disabled");return 5;}
 if(!attach_hook->enable()||!merge_hook->enable()||!unlink_hook->enable()||!copy_hook->enable()){status=5;log("hook enable failed; replacement disabled");return 5;}
 ready=true;status=2;log("0.6.7 protagonist frame-event prefab path replacement active");return 2;
}
}
extern "C" __declspec(dllexport) unsigned BiJiAoNeiTiHuanStatus(){return status;}
extern "C" __declspec(dllexport) unsigned BiJiAoNeiTiHuanSwaps(){return swaps;}
extern "C" __declspec(dllexport) unsigned BiJiAoNeiTiHuanAttaches(){return attaches;}
extern "C" __declspec(dllexport) unsigned BiJiAoNeiTiHuanUnlinks(){return unlinks;}
extern "C" BOOL WINAPI DllMain(HINSTANCE module,DWORD why,LPVOID){if(why==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,start,nullptr,0,nullptr);if(t)CloseHandle(t);}return TRUE;}
