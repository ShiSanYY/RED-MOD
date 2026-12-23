#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "safetyhook.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <cstring>
using Function = std::uintptr_t (*)(std::uintptr_t);
Function next{};
unsigned calls{};
std::uintptr_t callback(std::uintptr_t object) {
    ++calls;
    return next(object);
}
int wmain(int argc, wchar_t** argv) {
    assert(argc == 2);
    // Identical 6-byte prologue to RVA 33fcae0. Local function returns the
    // uint32 at object+0xa0, allowing ABI and exactly-once forwarding checks.
    const unsigned char code[]{0x40,0x53,0x48,0x83,0xec,0x20,0x8b,0x81,0xa0,0,0,0,
                               0x48,0x83,0xc4,0x20,0x5b,0xc3};
    auto page = VirtualAlloc(nullptr, 4096, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    assert(page);
    std::memcpy(page, code, sizeof(code));
    DWORD prior{};
    assert(VirtualProtect(page, 4096, PAGE_EXECUTE_READ, &prior));
    FlushInstructionCache(GetCurrentProcess(), page, sizeof(code));
    auto function = reinterpret_cast<Function>(page);
    std::array<std::uint32_t, 64> object{};
    object[40] = 0x76543210;
    assert(function(reinterpret_cast<std::uintptr_t>(object.data())) == object[40]);
    auto hook = safetyhook::InlineHook::create(page, &callback, safetyhook::InlineHook::StartDisabled);
    assert(hook);
    next = hook->original<Function>();
    assert(hook->enable());
    for (unsigned i = 0; i < 3000; ++i) {
        object[40] = i;
        assert(function(reinterpret_cast<std::uintptr_t>(object.data())) == i);
    }
    assert(calls == 3000);
    assert(hook->disable());
    assert(std::memcmp(page, code, sizeof(code)) == 0);
    hook->reset();
    VirtualFree(page, 0, MEM_RELEASE);
    // Load only into this test process; a non-game host must be rejected.
    auto module = LoadLibraryW(argv[1]);
    assert(module);
    auto status = reinterpret_cast<unsigned (*)()>(GetProcAddress(module, "MaoMaoStatus"));
    assert(status);
    for (unsigned i = 0; i < 200 && status() == 0; ++i) Sleep(10);
    assert(status() == 3);
    // Retain until process exit: status is published just before worker return.
    std::puts("3000 exact-prologue hook calls passed; foreign host refused; no game process modified");
}
