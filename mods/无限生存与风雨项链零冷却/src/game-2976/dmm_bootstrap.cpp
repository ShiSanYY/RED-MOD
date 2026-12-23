#include "controlled_actor.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <cwchar>
extern "C" {
BOOL WINAPI SurvivalResourcesAttach(HINSTANCE,DWORD,LPVOID);
BOOL WINAPI SurvivalProtectionAttach(HINSTANCE,DWORD,LPVOID);
DWORD WINAPI SurvivalStartResources(void*);
DWORD WINAPI SurvivalStartProtection(void*);
DWORD WINAPI SurvivalStopResources(void*);
DWORD WINAPI SurvivalStopProtection(void*);
}
namespace {
std::atomic<DWORD> initialization{0xffffffffu};
std::atomic<bool> stopped{};
std::atomic<DWORD> near_reservation{};
DWORD WINAPI initialize(void*){
 wchar_t path[32768]{};
 if(!GetModuleFileNameW(nullptr,path,32768)){initialization=3;return 3;}
 auto leaf=std::wcsrchr(path,L'\\');leaf=leaf?leaf+1:path;
 if(_wcsicmp(leaf,L"CrimsonDesert.exe")){initialization=3;return 3;}
 if(!meditation::observer_host::supported_file(path)){initialization=10;return 10;}
 // A valid game may remain at its menus for any duration. Wait for a stable
 // controllable actor instead of consuming a one-shot initialization attempt.
 HMODULE pin{};
 if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,
 reinterpret_cast<LPCWSTR>(&initialize),&pin)){initialization=11;return 11;}
 auto base=reinterpret_cast<survival::live::A>(GetModuleHandleW(nullptr));
 // Reserve a nearby allocator pool before waiting for world/actor loading.
 // Only private process memory is allocated here; no game code is touched.
 auto allocator=safetyhook::Allocator::global();
 auto near_pool=allocator->allocate_near({reinterpret_cast<uint8_t*>(base+0x1799225),reinterpret_cast<uint8_t*>(base+0xc7efdeb)},1024);
 near_reservation=near_pool?1:2;
 unsigned stable{};survival::live::A previous{};
 while(!stopped){
  survival::live::Memory m;survival::live::Player player;
  if(survival::live::current(m,base,player)){
   stable=player.actor==previous?stable+1:1;previous=player.actor;
   if(stable>=3)break;
  }else{stable=0;previous=0;}
  Sleep(250);
 }
 if(stopped){initialization=0;return 0;}
 auto resource=SurvivalStartResources(nullptr);
 if(resource!=2){initialization=100+resource;return initialization;}
 auto protection=SurvivalStartProtection(nullptr);
 if(protection!=2){SurvivalStopResources(nullptr);SurvivalStopProtection(nullptr);initialization=200+protection;return initialization;}
 if(stopped){SurvivalStopResources(nullptr);SurvivalStopProtection(nullptr);initialization=0;return 0;}
 initialization=2;return 2;
}
}
extern "C" __declspec(dllexport) DWORD WINAPI CrimsonSurvivalInitializationResult(){return initialization;}
extern "C" __declspec(dllexport) DWORD WINAPI CrimsonSurvivalNearReservation(){return near_reservation;}
extern "C" __declspec(dllexport) DWORD WINAPI CrimsonSurvivalStop(){stopped=true;SurvivalStopResources(nullptr);SurvivalStopProtection(nullptr);initialization=0;return 0;}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID reserved){
 if(reason==DLL_PROCESS_ATTACH){
  SurvivalResourcesAttach(module,reason,reserved);SurvivalProtectionAttach(module,reason,reserved);
  HANDLE thread=CreateThread(nullptr,0,initialize,nullptr,0,nullptr);
  if(!thread){initialization=12;return TRUE;}CloseHandle(thread);
 }
 return TRUE;
}
