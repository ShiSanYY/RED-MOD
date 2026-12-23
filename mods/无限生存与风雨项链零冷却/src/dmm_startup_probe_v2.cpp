// Disabled preparation only, using the 1.0.3 allocator and all production sites.
#include "observer_host.hpp"
#include "prepare_hook.hpp"
#include "protection_sites.hpp"
#include <atomic>
#include <cwchar>
#include <vector>
namespace {
std::atomic<DWORD> result{0xffffffffu};
DWORD WINAPI probe(void*){
 wchar_t path[32768]{};
 if(!GetModuleFileNameW(nullptr,path,32768))return result=3;
 auto leaf=std::wcsrchr(path,L'\\');leaf=leaf?leaf+1:path;
 if(_wcsicmp(leaf,L"CrimsonDesert.exe"))return result=3;
 if(!meditation::observer_host::supported_file(path))return result=10;
 const auto base=reinterpret_cast<uintptr_t>(GetModuleHandleW(nullptr));
 std::vector<survival::ProtectionSite> sites={
 {0x1718140,5,{0x48,0x89,0x5c,0x24,0x08}},
 {0x171e613,5,{0x48,0x8b,0x5c,0x24,0x38}},
 {0xc4e6a8b,6,{0x53,0x55,0x56,0x57,0x41,0x56}}};
 for(auto s:survival::protection_sites)sites.push_back(s);
 DWORD code=2;
 {
  std::vector<safetyhook::MidHook> prepared;
  for(unsigned i=0;i<sites.size();++i){
   auto& s=sites[i];auto target=reinterpret_cast<void*>(base+s.rva);
   unsigned char raw[16]{};SIZE_T n{};
   if(!ReadProcessMemory(GetCurrentProcess(),target,raw,s.size,&n)||n!=s.size||std::memcmp(raw,s.bytes,s.size)){code=(i+1)*100000+90000;break;}
   auto hook=safetyhook::MidHook::create(target,[](safetyhook::Context&){},safetyhook::MidHook::StartDisabled);
   if(!hook){code=(i+1)*100000+survival::hook_error(hook.error());break;}
   if(hook->original_bytes().size()!=s.size){code=(i+1)*100000+1000+static_cast<DWORD>(hook->original_bytes().size());break;}
   prepared.push_back(std::move(*hook));
  }
 } // All hooks remain disabled and are destroyed before publishing the result.
 return result=code;
}
}
extern "C" __declspec(dllexport) DWORD WINAPI StartupProbeResult(){return result;}
BOOL WINAPI DllMain(HINSTANCE,DWORD why,LPVOID){
 if(why==DLL_PROCESS_ATTACH){auto h=CreateThread(nullptr,0,probe,nullptr,0,nullptr);if(h)CloseHandle(h);else result=12;}
 return TRUE;
}
