#pragma once
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <cwchar>

// ABI v1: every independently linked ASI opens this same kernel mutex.
// The name is session-local and PID-scoped; other games do not block this game.
namespace redmod {
inline HANDLE patch_mutex() noexcept {
    // Deliberately process-lifetime. Do not close a cached handle during DLL detach.
    static HANDLE handle=[]() noexcept {
        wchar_t name[96]{};
        std::swprintf(name,96,L"Local\\REDMOD.PatchCoordinator.v1.%lu",GetCurrentProcessId());
        return CreateMutexW(nullptr,FALSE,name);
    }();
    return handle;
}
class ProcessPatchGuard final {
    DWORD saved_error_=GetLastError();
    HANDLE handle_{};
    bool owned_{};
public:
    explicit ProcessPatchGuard(DWORD timeout=10000) noexcept : handle_(patch_mutex()) {
        if(handle_) {
            const auto result=WaitForSingleObject(handle_,timeout);
            // Windows mutexes are recursive for the owning thread. Abandonment
            // grants ownership; each hook still checks/restores its own bytes.
            owned_=result==WAIT_OBJECT_0||result==WAIT_ABANDONED;
        }
        SetLastError(saved_error_);
    }
    ~ProcessPatchGuard() {
        if(owned_)ReleaseMutex(handle_);
        SetLastError(saved_error_);
    }
    ProcessPatchGuard(const ProcessPatchGuard&)=delete;
    ProcessPatchGuard& operator=(const ProcessPatchGuard&)=delete;
    explicit operator bool() const noexcept {return owned_;}
};
}
