#include "element_policy.hpp"
#include "completion_policy.hpp"
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>
#include <atomic>
#include <cstdio>
#include <string>
#include <cstring>
#include "policy.hpp"
#include "auto_policy.hpp"
#include "learning_policy.hpp"
#include "request_style.hpp"
#include "safetyhook.hpp"
namespace {
std::atomic<unsigned> status{};
std::atomic<bool> auto_enabled{};
std::atomic<unsigned> auto_status{};
safetyhook::MidHook* frame_hook{};
safetyhook::InlineHook* learning_hook{};
safetyhook::InlineHook* request_result_hook{};
std::atomic<bool> learning_enabled{};
std::atomic<bool> scene_retry_requested{};
std::atomic<std::uint64_t> pending_request{};
std::atomic<std::uint64_t> request_generation{1}, completed_generation{};
jineng::SceneGate scene_gate;
jineng::AutoQueue queue;
jineng::A queue_component{},queue_data{};
jineng::A image_base{};
std::atomic_flag frame_busy=ATOMIC_FLAG_INIT;
jineng::CompletionNotice completion_notice;
std::atomic<bool> popup_busy{};
std::atomic<std::uint64_t> context_generation{1};
constexpr wchar_t log_path[]=L"E:\\RED MOD\\mods\\技能升级解限和派遣任务要求解除\\research\\runtime\\JiNeng.log";
void log(const char* text){
 OutputDebugStringA(text);
 auto h=CreateFileW(log_path,FILE_APPEND_DATA,FILE_SHARE_READ|FILE_SHARE_WRITE,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(h!=INVALID_HANDLE_VALUE){DWORD n{};char prefix[96];SYSTEMTIME time{};GetLocalTime(&time);std::snprintf(prefix,sizeof(prefix),"[%02u:%02u:%02u.%03u pid=%lu] ",time.wHour,time.wMinute,time.wSecond,time.wMilliseconds,GetCurrentProcessId());WriteFile(h,prefix,DWORD(std::strlen(prefix)),&n,nullptr);WriteFile(h,text,DWORD(std::strlen(text)),&n,nullptr);WriteFile(h,"\r\n",2,&n,nullptr);CloseHandle(h);}
}
bool host_ok(){
 wchar_t path[32768]{};if(!GetModuleFileNameW(nullptr,path,32768))return false;
 std::wstring name(path);name=name.substr(name.find_last_of(L"\\/")+1);
 if(name!=L"CrimsonDesert.exe")return false;
 HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,nullptr);
 if(f==INVALID_HANDLE_VALUE)return false;
 BCRYPT_ALG_HANDLE alg{};BCRYPT_HASH_HANDLE hash{};bool ok=false;
 if(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)>=0 && BCryptCreateHash(alg,&hash,nullptr,0,nullptr,0,0)>=0){
  std::vector<unsigned char> b(1024*1024);DWORD n{};bool good=true;
  for(;;){if(!ReadFile(f,b.data(),DWORD(b.size()),&n,nullptr)){good=false;break;}if(!n)break;if(BCryptHashData(hash,b.data(),n,0)<0){good=false;break;}}
  unsigned char digest[32]{};char hex[65]{};
  if(good&&BCryptFinishHash(hash,digest,32,0)>=0){for(unsigned i=0;i<32;++i)std::snprintf(hex+i*2,3,"%02x",digest[i]);ok=std::strcmp(hex,jineng::host_hash)==0;}
 }
 if(hash)BCryptDestroyHash(hash);if(alg)BCryptCloseAlgorithmProvider(alg,0);CloseHandle(f);return ok;
}
struct Memory {
 template<class T> bool cas(jineng::A p,std::uint64_t old,std::uint64_t value){
  static_assert(std::atomic_ref<T>::is_always_lock_free);
  T expected=static_cast<T>(old);return std::atomic_ref<T>(*reinterpret_cast<T*>(p)).compare_exchange_strong(expected,static_cast<T>(value));
 }
 bool read(jineng::A p,void* b,std::size_t n){SIZE_T done{};return jineng::pointer(p)&&ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(p),b,n,&done)&&done==n;}
 bool writable(jineng::A p,unsigned n){
  MEMORY_BASIC_INFORMATION m{};if(!VirtualQuery(reinterpret_cast<void*>(p),&m,sizeof(m)))return false;
  auto prot=m.Protect&0xff;return m.State==MEM_COMMIT&&!(m.Protect&(PAGE_GUARD|PAGE_NOACCESS))
   &&(prot==PAGE_READWRITE||prot==PAGE_WRITECOPY)&&p+n<=reinterpret_cast<jineng::A>(m.BaseAddress)+m.RegionSize;
 }
 bool exchange(jineng::A p,unsigned n,std::uint64_t old,std::uint64_t value){
  if(!writable(p,n))return false;
  if(n==1)return cas<std::uint8_t>(p,old,value);
  if(n==2)return cas<std::uint16_t>(p,old,value);
  if(n==4)return cas<std::uint32_t>(p,old,value);
  return false;
 }
};
jineng::A check_learning(jineng::A component,jineng::A result,jineng::A index,unsigned wanted,
 unsigned char reason,jineng::A materials,jineng::A total){
 Memory m;
 bool automatic=false;std::uint16_t row{};
 if(auto_enabled.load(std::memory_order_acquire)&&jineng::read(m,index,row))
  for(const auto& t:auto_targets)if(t.knowledge==row){
   automatic=pending_request.load(std::memory_order_acquire)==((std::uint64_t(t.key)<<32)|wanted);break;
  }
 if(learning_enabled.load(std::memory_order_acquire)
  &&jineng::free_skill_request(m,image_base,component,index,wanted,reason,materials,total,result,automatic)){
  // ABI proven by UI f824b5 and server 2aa6c65: zero result is success;
  // empty output vector means no charges. Original transaction/effects run after this check.
  *reinterpret_cast<unsigned*>(result)=0;
  return result;
 }
 return learning_hook->call<jineng::A>(component,result,index,wanted,reason,materials,total);
}
bool install_learning(){
 Memory m;
 constexpr unsigned char expected[]={0x44,0x89,0x4c,0x24,0x20,0x4c,0x89,0x44,0x24,0x18};
 unsigned char actual[sizeof(expected)]{};
 if(!m.read(image_base+0x2140790,actual,sizeof(actual))||std::memcmp(actual,expected,sizeof(actual)))return false;
 auto hook=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x2140790),check_learning,safetyhook::InlineHook::StartDisabled);
 if(!hook)return false;
 learning_hook=new safetyhook::InlineHook(std::move(*hook));
 if(!learning_hook->enable())return false;
 learning_enabled.store(true,std::memory_order_release);return true;
}
jineng::A server_request(jineng::A component,jineng::A result,jineng::A key,unsigned level,unsigned char reason){
 const auto generation=request_generation.load(std::memory_order_acquire);
 auto ret=request_result_hook->call<jineng::A>(component,result,key,level,reason);
 Memory m;unsigned skill_key{},error{};
 if(auto_enabled.load(std::memory_order_acquire)&&generation==request_generation.load(std::memory_order_acquire)&&jineng::read(m,key,skill_key)&&jineng::read(m,result,error)
  &&pending_request.load(std::memory_order_acquire)==((std::uint64_t(skill_key)<<32)|level)){
  for(const auto& t:auto_targets)if(t.key==skill_key){
   char msg[160];std::snprintf(msg,sizeof(msg),"JiNeng server: skill=%u level=%u reason=%u result=0x%08x",skill_key,level,unsigned(reason),error);log(msg);
   // 2850 native 2b27f8c / global 6bbbc24: field-access handle unavailable.
   // This occurs before the knowledge/learning check, not a skill prerequisite failure.
   if(!error)completed_generation.store(generation,std::memory_order_release);
   if(error==0xc6cff771){scene_retry_requested=true;log("JiNeng auto: field access unavailable; bounded delayed retry requested.");}
   else if(error){auto_enabled=false;auto_status=6;log("JiNeng auto: STOPPED after native request error; no further automatic requests this run. Native error is not suppressed.");}
   break;
  }
 }
 return ret;
}
bool install_request_result(){
 Memory m;constexpr unsigned char expected[]={0x48,0x89,0x5c,0x24,0x10};unsigned char actual[sizeof(expected)]{};
 if(!m.read(image_base+0x2bf61f0,actual,sizeof(actual))||std::memcmp(actual,expected,sizeof(actual)))return false;
 auto hook=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x2bf61f0),server_request,safetyhook::InlineHook::StartDisabled);
 if(!hook)return false;
 request_result_hook=new safetyhook::InlineHook(std::move(*hook));
 return bool(request_result_hook->enable());
}
DWORD WINAPI completion_popup(void* token){
 const auto generation=reinterpret_cast<std::uintptr_t>(token);
 DWORD pid{};GetWindowThreadProcessId(GetForegroundWindow(),&pid);
 if(generation==context_generation.load(std::memory_order_acquire)&&auto_enabled.load()&&auto_status.load()==4&&pid==GetCurrentProcessId()){
  MessageBoxW(nullptr,L"技能升级完毕",L"JiNeng",MB_OK|MB_ICONINFORMATION|MB_SETFOREGROUND);
  log("JiNeng: completion popup closed.");
 }
 popup_busy=false;return 0;
}
void notify_completion(unsigned result){
 completion_notice.observe(result);
 DWORD pid{};GetWindowThreadProcessId(GetForegroundWindow(),&pid);
 if(!completion_notice.eligible(result,pid==GetCurrentProcessId(),popup_busy.load()))return;
 if(popup_busy.exchange(true))return;
 const auto generation=context_generation.load(std::memory_order_acquire);
 auto thread=CreateThread(nullptr,0,completion_popup,reinterpret_cast<void*>(generation),0,nullptr);
 if(thread){completion_notice.started();CloseHandle(thread);log("JiNeng: completion popup scheduled.");}
 else {popup_busy=false;log("JiNeng: completion popup thread unavailable; will retry.");}
}
void clear_context(std::uint64_t now){
 context_generation.fetch_add(1,std::memory_order_acq_rel);completion_notice.reset();
 request_generation.fetch_add(1,std::memory_order_acq_rel);pending_request=0;completed_generation=0;
 scene_retry_requested=false;queue.reset(0,now);scene_gate={};queue_component=0;queue_data=0;
}
void auto_frame(safetyhook::Context&){
 if(!auto_enabled.load(std::memory_order_acquire)||frame_busy.test_and_set())return;
 struct Guard {~Guard(){frame_busy.clear();}} guard;
 Memory m;using jineng::A;A world{},manager{},user{},actor{},components{},knowledge{},vtable{},data{},network{};
 auto p=[&](A at,A& out){return jineng::ptr(m,at,out);};
 unsigned char connected{};
 if(!p(image_base+0x6d69190,world)||!p(world+0x30,manager)||!p(manager+0x58,user)||!p(user+0xd8,actor)
  ||!p(actor+0x68,components)||!p(components+0x150,knowledge)||!p(knowledge,vtable)||vtable!=image_base+0x55be238
  ||!p(knowledge+0x18,data)||!p(image_base+0x6d69170,network)||!jineng::read(m,network+0x112,connected)||!connected){
  clear_context(GetTickCount64());return;
 }
 A owner{};if(!p(knowledge+8,owner)||owner!=actor){clear_context(GetTickCount64());return;}
 if(queue.actor!=actor||queue_component!=knowledge||queue_data!=data){clear_context(GetTickCount64());queue_component=knowledge;queue_data=data;queue.reset(actor,GetTickCount64());pending_request=0;scene_retry_requested=false;}
 const auto now=GetTickCount64();
 if(scene_retry_requested.exchange(false)){
  pending_request=0;
  if(!queue.defer_scene(now)){auto_enabled=false;auto_status=6;log("JiNeng auto: STOPPED; field retry limit or missing pending request.");return;}
  log("JiNeng auto: deferred pending skill; retry backoff is 10/20/30 seconds, at most three retries.");
 }
 // Mirror the client field accessor's actor flags and world holder (97d000).
 // This is a readiness check, not a bypass of scene lifetime/locking rules.
 unsigned char in_scene{},alternate_scene{};A field_holder{},field{};
 const bool scene_valid=jineng::read(m,actor+0xc0,in_scene)&&jineng::read(m,actor+0xc2,alternate_scene)
  &&(in_scene||alternate_scene)&&p(world+0xc8,field_holder)&&p(field_holder,field);
 if(!scene_valid||(scene_gate.tracking&&(scene_gate.actor!=actor||scene_gate.field!=field))){
  if(queue.actor)log("JiNeng auto: scene/context changed; discard local pending state and wait for fresh context.");
  clear_context(now);return;
 }
 const bool scene_ready=scene_gate.update(actor,field,scene_valid,now);
 if(!scene_ready)return;
 if(queue.pending<jineng::AutoQueue::count&&completed_generation.load(std::memory_order_acquire)==request_generation.load(std::memory_order_acquire))queue.acknowledged=true;
 auto read_level=[&](std::size_t i,unsigned& level){return jineng::read(m,data+auto_targets[i].knowledge*24,level)&&level<=100;};
 auto request=[&](std::size_t i,unsigned level){
  const auto& t=auto_targets[i];A table{},array{},skill{},kn_table{},kn_array{},kn{};unsigned n{},key{},cap{};std::uint16_t row{};
  if(!p(image_base+0x6d69af0,table)||!jineng::read(m,table+8,n)||n!=2069||!p(table+0x58,array)||!p(array+t.skill*8,skill)
   ||!jineng::read(m,skill,key)||key!=t.key||!jineng::read(m,skill+0xa0,row)||row!=t.knowledge
   ||!p(image_base+0x6d69a98,kn_table)||!p(kn_table+0x58,kn_array)||!p(kn_array+t.knowledge*8,kn)
   ||!jineng::read(m,kn,key)||key!=t.knowledge_key||!jineng::read(m,kn+0x90,cap)||cap!=t.cap||level>cap)return false;
  // Original client request serializer: skill key, target level, learning reason.
  // The game owns validation, effects, replication and normal save updates.
  using Send=void(*)(A,unsigned,A,const unsigned*,const unsigned char*);
  unsigned char reason{};
  if(!jineng::learning_reason(m,kn,level,cap,reason)){log("JiNeng auto: unsupported or unreadable native learning style; stopping without a request.");return false;}
  request_generation.fetch_add(1,std::memory_order_acq_rel);completed_generation=0;
  pending_request.store((std::uint64_t(t.key)<<32)|level,std::memory_order_release);
  reinterpret_cast<Send>(image_base+0xc130a0)(actor,0,skill,&level,&reason);
  char msg[160];std::snprintf(msg,sizeof(msg),"JiNeng auto: requested skill=%u knowledge=%u level=%u/%u reason=%u",t.key,t.knowledge_key,level,cap,unsigned(reason));log(msg);
  return true;
 };
 auto result=queue.step(actor,now,read_level,request);
 if(result==1||result==2||result==4||result==5)pending_request=0;
 if(!auto_enabled.load(std::memory_order_acquire))return;
 if(result==2){auto_enabled=false;auto_status=6;log("JiNeng auto: STOPPED after missing/stale confirmation or level regression. No further requests this run.");return;}
 if(result==4&&auto_status.exchange(4)!=4)log("JiNeng auto: all 174 skill records (162 main + 12 elemental branches) confirmed at original maximum in current knowledge component.");
 else if(result==5&&auto_status.exchange(5)!=5)log("JiNeng auto: incomplete; one or more requests rejected or timed out. Character switch/reload allows a new pass.");
 else if(result==3)auto_status=2;
 notify_completion(result);
}
bool install_auto(){
 Memory m;
 constexpr unsigned char expected[]={0x49,0x8b,0x45,0x60,0xc5,0xfa,0x10,0x50,0x6c};
 unsigned char actual[sizeof(expected)]{};
 if(!m.read(image_base+0xad25b4,actual,sizeof(actual))||std::memcmp(expected,actual,sizeof(actual)))return false;
 constexpr unsigned char sender[]={0x48,0x89,0x5c,0x24,0x08};
 if(!m.read(image_base+0xc130a0,actual,sizeof(sender))||std::memcmp(sender,actual,sizeof(sender)))return false;
 auto hook=safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+0xad25b4),auto_frame,safetyhook::MidHook::StartDisabled);
 if(!hook)return false;
 frame_hook=new safetyhook::MidHook(std::move(*hook));
 if(!frame_hook->enable())return false;
 auto_enabled.store(true,std::memory_order_release);auto_status=1;return true;
}
DWORD WINAPI worker(void* module){
 status=1;
 if(!host_ok()){status=3;log("JiNeng 0.3.10: unsupported host; no edits.");return 0;}
 HMODULE pin{};if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){status=4;return 0;}
 wchar_t file[32768]{};if(!GetModuleFileNameW(static_cast<HMODULE>(module),file,32768)){status=4;return 0;}
 std::wstring ini(file);ini=ini.substr(0,ini.find_last_of(L"\\/")+1)+L"JiNeng.ini";
 bool skills=GetPrivateProfileIntW(L"JiNeng",L"EnableSkills",1,ini.c_str())!=0;
 bool dispatch=GetPrivateProfileIntW(L"JiNeng",L"EnableDispatch",1,ini.c_str())!=0;
 bool automatic=skills&&GetPrivateProfileIntW(L"JiNeng",L"AutoMaxSkills",1,ini.c_str())!=0;
 log("JiNeng 0.3.10: exact 2976 host verified; waiting for static tables. Gameplay verification pending.");
 const auto base=reinterpret_cast<jineng::A>(GetModuleHandleW(nullptr));Memory m;std::vector<jineng::Edit> edits,again;
 image_base=base;
 for(unsigned attempt=0;attempt<600;++attempt){
  if(jineng::prepare_all(m,base,skills,dispatch,edits)){
   if(!jineng::prepare_all(m,base,skills,dispatch,again)||again.size()!=edits.size()){Sleep(500);continue;}
   bool stable=true;for(std::size_t i=0;i<edits.size();++i)if(again[i].at!=edits[i].at)stable=false;
   if(!stable){Sleep(500);continue;}
   if(!jineng::commit(m,edits)){status=4;log("JiNeng: compare/exchange conflict; rollback attempted; restart with plugin disabled before retry.");return 0;}
   status=2;char message[160]{};std::snprintf(message,sizeof(message),"JiNeng: applied %zu scalar edits; skills=%u dispatch=%u; no direct game/save file writes.",edits.size(),unsigned(skills),unsigned(dispatch));log(message);
   if(skills&&!install_learning()){auto_status=3;log("JiNeng: scoped learning check hook failed; automatic mode unavailable.");return 0;}
   if(automatic&&(!install_request_result()||!install_auto())){auto_status=3;learning_enabled=false;log("JiNeng auto: hook verification/installation failed; automatic mode unavailable.");}
   else if(automatic)log("JiNeng auto: enabled; waits for loaded character, submits native requests, confirms actual levels.");
   return 0;
  }
  Sleep(500);
 }
 status=4;log("JiNeng: tables not ready or baseline mismatch after 300 seconds; no edits.");return 0;
}
}
extern "C" __declspec(dllexport) unsigned JiNengStatus(){return status.load();}
extern "C" __declspec(dllexport) unsigned JiNengAutoStatus(){return auto_status.load();}
BOOL WINAPI DllMain(HINSTANCE m,DWORD reason,LPVOID){
 if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(m);auto h=CreateThread(nullptr,0,worker,m,0,nullptr);if(h)CloseHandle(h);else status=4;}return TRUE;
}
