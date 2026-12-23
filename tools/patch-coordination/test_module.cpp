#include "safetyhook.hpp"
#include "process_patch_guard.hpp"
#include <utility>
static safetyhook::InlineHook* hook;
static int replacement(){return 77;}
extern "C" __declspec(dllexport) int Setup(void* target){
    auto made=safetyhook::InlineHook::create(target,&replacement,safetyhook::InlineHook::StartDisabled);
    if(!made)return 0;
    hook=new safetyhook::InlineHook(std::move(*made));return 1;
}
extern "C" __declspec(dllexport) int Enable(){return hook&&bool(hook->enable());}
extern "C" __declspec(dllexport) int Disable(){return hook&&bool(hook->disable());}
extern "C" __declspec(dllexport) int Guard(DWORD timeout){redmod::ProcessPatchGuard g(timeout);return bool(g);}
extern "C" __declspec(dllexport) int Nested(int(*other)(DWORD)){
    redmod::ProcessPatchGuard g;return g&&other(50);
}
extern "C" __declspec(dllexport) int Hold(HANDLE ready,HANDLE release){
    redmod::ProcessPatchGuard g;
    if(!g)return 0;SetEvent(ready);
    const auto result=WaitForSingleObject(release,5000);return result==WAIT_OBJECT_0;
}
