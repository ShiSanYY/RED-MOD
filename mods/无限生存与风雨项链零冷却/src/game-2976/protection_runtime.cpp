// Companion to the validated resource trial. Dormant until explicit Start.
#include "controlled_actor.hpp"
#include "protection_policy.hpp"
#include "safetyhook.hpp"
#include "prepare_hook.hpp"
#include "protection_sites.hpp"
#include <atomic>
#include "runtime_config.hpp"
#include <cwchar>
#include <limits>
namespace {
using namespace survival::live;
A base{};
survival::PreparationStatus preparation;
template<class Hook,class Create> std::optional<Hook> prepare(unsigned index,Create create){
 const auto& s=survival::protection_sites[index];
 return survival::prepare_exact<Hook>(reinterpret_cast<void*>(base+s.rva),s.bytes,s.size,create,preparation,index+1);
}
std::atomic<unsigned> state{};
std::atomic<bool> active{};
HINSTANCE self_module{};std::atomic<unsigned> feature_mask{63};
std::atomic<unsigned long long> deadline{},changes{},necklace_changes{},death_changes{},breath_changes{};
std::atomic<A> server_actor{};
safetyhook::MidHook *discovery{},*death{};
safetyhook::InlineHook *consume{},*query{},*evaluate{};
bool enabled(){return active.load()&&GetTickCount64()<deadline.load();}
template<class T> bool write(A at,const T& value){SIZE_T n{};return WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(at),&value,sizeof(value),&n)&&n==sizeof(value);}
bool matching_necklace(A at,std::uint16_t row,survival::Cooldown& data){
 if(!(feature_mask.load()&survival::Necklace)||row!=3659)return false;
 Memory m;Player p;if(!current(m,base,p))return false;
 for(A actor:{p.actor,server_actor.load()}){
  if(!actor)continue;
  Necklace n;if(!necklace(m,base,p,actor,n)||n.cooldown!=at)continue;
  return read(m,at,data)&&survival::ready_necklace(true,row,data);
 }
 return false;
}
void refill(A actor){
 if(!(feature_mask.load()&survival::Necklace))return;
 Memory m;Player p;Necklace n;
 if(!current(m,base,p)||!necklace(m,base,p,actor,n))return;
 survival::Cooldown before{};if(!read(m,n.cooldown,before))return;
 auto ready=before;if(!survival::ready_necklace(true,3659,ready))return;
 if(ready.available==before.available&&ready.end==before.end)return;
 survival::Cooldown verified{};if(!matching_necklace(n.cooldown,3659,verified))return;
 // Write only the two proven fields; preserve native period and maximum.
 if(write(n.cooldown+16,ready.end)&&write(n.cooldown,ready.available)){++necklace_changes;++changes;}
}
void on_get(safetyhook::Context& c){
 if(!enabled())return;
 Memory m;Player p;A status{},actor{},table{},root{};
 if(!current(m,base,p)||!ptr(m,c.rcx,status)||!ptr(m,status+8,actor)||!belongs(m,base,p,actor)
 ||!ptr(m,actor+0x68,table)||!ptr(m,table+0x20,root)||root!=status||!ptr(m,status+0x18,root)||root!=c.rcx)return;
 if(actor!=p.actor)server_actor=actor;
 // The callback is on the owning game thread. Bound scans to ten per second.
 thread_local A last_actor{};thread_local unsigned long long last_tick{};
 auto now=GetTickCount64();if(last_actor==actor&&now-last_tick<100)return;
 last_actor=actor;last_tick=now;refill(actor);
}
bool on_consume(A data,std::uint16_t row,std::uint64_t amount){
 survival::Cooldown ready{};
 if(enabled()&&matching_necklace(data,row,ready)){
  if(write(data+16,ready.end)&&write(data,ready.available)){++necklace_changes;++changes;return true;}
 }
 return consume->call<bool>(data,row,amount);
}
std::uint32_t on_query(A data,std::uint16_t row){
 survival::Cooldown ready{};
 if(enabled()&&matching_necklace(data,row,ready))return ready.maximum;
 return query->call<std::uint32_t>(data,row);
}
bool breath_value(A entry,std::int64_t& full){
 Memory m;std::int32_t kind{};
 if(!read(m,entry,kind)||kind!=24)return false;
 Player p;if(!current(m,base,p))return false;
 for(A actor:{p.actor,server_actor.load()}){
  A table{},status{},root{},back{},entries{};std::uint32_t count{};
  if(!actor||!belongs(m,base,p,actor)||!ptr(m,actor+0x68,table)||!ptr(m,table+0x20,status)
  ||!ptr(m,status+0x18,root)||!ptr(m,root,back)||back!=status||!ptr(m,root+0x58,entries)
  ||!read(m,root+0x60,count)||!count||count>64||entry<entries||(entry-entries)%0x90||(entry-entries)/0x90>=count)continue;
  std::int64_t maximum{},extra{},minimum{};
  if(!read(m,entry+0x18,maximum)||!read(m,entry+0x20,extra)||!read(m,entry+0x28,minimum)
  ||maximum<=0||extra<0||maximum>std::numeric_limits<std::int64_t>::max()-extra||minimum<0||minimum>maximum+extra)return false;
  full=maximum+extra;return belongs(m,base,p,actor);
 }
 return false;
}
A on_evaluate(A entry,A output,A time,A fraction){
 A result=evaluate->call<A>(entry,output,time,fraction);
 if(enabled()&&(feature_mask.load()&survival::Drowning)&&result==output){
  std::int64_t full{},before{};Memory m;
  if(breath_value(entry,full)&&read(m,output,before)&&before!=full&&write(output,full)){++breath_changes;++changes;}
 }
 return result;
}
void on_death(safetyhook::Context& c){
 if(!enabled()||!(feature_mask.load()&survival::Death))return;
 Memory m;if(!status_belongs(m,base,c.rcx))return;
 // Follow the game's existing invulnerability rejection path before it
 // constructs death state. Other actors and original rejection remain intact.
 if(c.rflags&0x40){++death_changes;++changes;}
 c.rflags=survival::reject_death_flags(c.rflags,true);
}
}
extern "C" __declspec(dllexport) DWORD WINAPI StartMod(void*){
 feature_mask=survival::load_config(self_module);
 unsigned expected=0;if(!state.compare_exchange_strong(expected,1)){
  if(state==2){deadline=std::numeric_limits<unsigned long long>::max();active=true;}return state;
 }
 wchar_t path[32768]{};if(!GetModuleFileNameW(nullptr,path,32768))return state=3;
 auto leaf=std::wcsrchr(path,L'\\');leaf=leaf?leaf+1:path;
 if(_wcsicmp(leaf,L"CrimsonDesert.exe")||!meditation::observer_host::supported_file(path))return state=3;
 base=reinterpret_cast<A>(GetModuleHandleW(nullptr));Memory m;Player p;
 if(!current(m,base,p))return state=4;
 for(const auto& site:survival::protection_sites){unsigned char raw[16]{};if(!m.read(base+site.rva,raw,site.size)||std::memcmp(raw,site.bytes,site.size))return state=5;}
 auto g=prepare<safetyhook::MidHook>(0,[&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x17adcc5),on_get,safetyhook::MidHook::StartDisabled);});if(!g||g->original_bytes().size()!=5)return state=6;
 discovery=new safetyhook::MidHook(std::move(*g));
 auto d=prepare<safetyhook::MidHook>(1,[&]{return safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x1799225),on_death,safetyhook::MidHook::StartDisabled);});if(!d||d->original_bytes().size()!=8)return state=6;
 death=new safetyhook::MidHook(std::move(*d));
 auto c=prepare<safetyhook::InlineHook>(2,[&]{return safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x24092a0),reinterpret_cast<void*>(&on_consume),safetyhook::InlineHook::StartDisabled);});if(!c)return state=6;
 if(c->original_bytes().size()!=5)return state=6;
 consume=new safetyhook::InlineHook(std::move(*c));
 auto q=prepare<safetyhook::InlineHook>(3,[&]{return safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x2409370),reinterpret_cast<void*>(&on_query),safetyhook::InlineHook::StartDisabled);});if(!q)return state=6;
 if(q->original_bytes().size()!=5)return state=6;
 query=new safetyhook::InlineHook(std::move(*q));
 auto e=prepare<safetyhook::InlineHook>(4,[&]{return safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x17b4040),reinterpret_cast<void*>(&on_evaluate),safetyhook::InlineHook::StartDisabled);});if(!e)return state=6;
 if(e->original_bytes().size()!=5)return state=6;
 evaluate=new safetyhook::InlineHook(std::move(*e));
 if(!discovery->enable()||!death->enable()||!consume->enable()||!query->enable()||!evaluate->enable())return state=6;
 deadline=std::numeric_limits<unsigned long long>::max();active=true;return state=2;
}
extern "C" __declspec(dllexport) DWORD WINAPI StopMod(void*){active=false;return 0;}
extern "C" __declspec(dllexport) DWORD WINAPI ModState(void*){return state;}
extern "C" __declspec(dllexport) DWORD WINAPI ModChanges(void*){return static_cast<DWORD>(changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI NecklaceChanges(void*){return static_cast<DWORD>(necklace_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI DeathBlocks(void*){return static_cast<DWORD>(death_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI BreathChanges(void*){return static_cast<DWORD>(breath_changes.load());}
extern "C" __declspec(dllexport) DWORD WINAPI LegacyRemainingMilliseconds(void*){auto now=GetTickCount64(),end=deadline.load();return active&&end>now?static_cast<DWORD>(end-now):0;}
extern "C" __declspec(dllexport) DWORD WINAPI EnabledFlags(void*){return feature_mask;}
extern "C" __declspec(dllexport) DWORD WINAPI ModActive(void*){return active.load();}
extern "C" __declspec(dllexport) DWORD WINAPI ProtectionPreparationStage(){return preparation.stage;}
extern "C" __declspec(dllexport) DWORD WINAPI ProtectionPreparationAttempt(){return preparation.attempt;}
extern "C" __declspec(dllexport) DWORD WINAPI ProtectionPreparationError(){return preparation.error;}
extern "C" BOOL WINAPI DllMain(HINSTANCE module,DWORD why,LPVOID){if(why==DLL_PROCESS_ATTACH)self_module=module;return TRUE;}
