#pragma once
#include "process_patch_guard.hpp"
#include <windows.h>

namespace meditation::boundary_vtable_slot {
// Swap the 2850 clock dispatch slot without touching the native function's code.
inline bool install(void* volatile* slot, void* expected, void* replacement) {
    redmod::ProcessPatchGuard guard;
    if (!guard || !slot || !expected || !replacement || expected == replacement) return false;
    DWORD previous{};
    if (!VirtualProtect(const_cast<void**>(slot), sizeof(void*), PAGE_READWRITE, &previous)) return false;
    const bool changed = InterlockedCompareExchangePointer(slot, replacement, expected) == expected;
    DWORD ignored{};
    const bool restored = VirtualProtect(const_cast<void**>(slot), sizeof(void*), previous, &ignored);
    if (!restored && changed) {
        InterlockedCompareExchangePointer(slot, expected, replacement);
        VirtualProtect(const_cast<void**>(slot), sizeof(void*), previous, &ignored);
    }
    return changed && restored;
}
} // namespace meditation::boundary_vtable_slot
