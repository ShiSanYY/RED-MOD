// Diagnostic only: never enable the prepared hook or change game instructions.
#include "observer_host.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <cwchar>
#include <cstring>
namespace {
std::atomic<DWORD> result{0xffffffffu};
DWORD WINAPI probe(void*){
 wchar_t path[32768]{};
 if(!GetModuleFileNameW(nullptr,path,32768))return result=3;
 auto leaf=std::wcsrchr(path,L'\\');leaf=leaf?leaf+1:path;
 if(_wcsicmp(leaf,L"CrimsonDesert.exe"))return result=3;
 if(!meditation::observer_host::supported_file(path))return result=10;
 auto target=reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr))+0x1718140;
 constexpr unsigned char expected[]={0x48,0x89,0x5c,0x24,0x08};
 unsigned char bytes[5]{};SIZE_T read{};
 if(!ReadProcessMemory(GetCurrentProcess(),target,bytes,5,&read)||read!=5||std::memcmp(bytes,expected,5))return result=5;
 auto h=safetyhook::MidHook::create(target,[](safetyhook::Context&){},safetyhook::MidHook::StartDisabled);
 DWORD status{};
 if(h)status=1000+static_cast<DWORD>(h->original_bytes().size());
 else if(h.error().type==safetyhook::MidHook::Error::BAD_ALLOCATION)status=2000+static_cast<DWORD>(h.error().allocator_error);
 else status=3000+static_cast<DWORD>(h.error().inline_hook_error.type);
 // h is destroyed while disabled: only private trampoline memory is released.
 h={};
 return result=status;
}
}
extern "C" __declspec(dllexport) DWORD WINAPI StartupProbeResult(){return result;}
BOOL WINAPI DllMain(HINSTANCE,DWORD why,LPVOID){
 if(why==DLL_PROCESS_ATTACH){auto h=CreateThread(nullptr,0,probe,nullptr,0,nullptr);if(h)CloseHandle(h);else result=12;}
 return TRUE;
}
