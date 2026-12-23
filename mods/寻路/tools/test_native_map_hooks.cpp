#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/native_map_hooks.hpp"

#include <cassert>
#include <array>
#include <cstdint>
#include <initializer_list>

int main() {
    auto* image = static_cast<std::uint8_t*>(VirtualAlloc(
        nullptr, 0x6000000, MEM_RESERVE, PAGE_NOACCESS));
    assert(image);
    constexpr std::uintptr_t world_offset = 0x5670068;
    constexpr std::uintptr_t mini_offset = 0x5674f18;
    constexpr std::uintptr_t world_code = 0xda8f60;
    constexpr std::uintptr_t mini_code = 0xe13cf0;
    for (auto offset : {world_offset, mini_offset, world_code, mini_code}) {
        auto* page = image + (offset & ~std::uintptr_t(0xfff));
        assert(VirtualAlloc(page, 0x1000, MEM_COMMIT, PAGE_READWRITE) == page);
    }
    auto* world = reinterpret_cast<void**>(image + world_offset);
    auto* mini = reinterpret_cast<void**>(image + mini_offset);
    void* const original_world = image + 0xda8f60;
    void* const original_mini = image + 0xe13cf0;
    constexpr std::array<std::uint8_t, 24> world_bytes{
        0x48,0x8b,0xc4,0x48,0x89,0x58,0x08,0x48,
        0x89,0x68,0x10,0x56,0x57,0x41,0x56,0x48,
        0x81,0xec,0xd0,0x00,0x00,0x00,0xc5,0xf8};
    constexpr std::array<std::uint8_t, 24> mini_bytes{
        0x48,0x8b,0xc4,0x48,0x89,0x58,0x08,0x55,
        0x56,0x57,0x41,0x54,0x41,0x55,0x41,0x56,
        0x41,0x57,0x48,0x8d,0xa8,0x08,0xff,0xff};
    for (std::size_t index = 0; index < world_bytes.size(); ++index) {
        image[world_code + index] = world_bytes[index];
        image[mini_code + index] = mini_bytes[index];
    }
    *world = original_world;
    *mini = original_mini;
    DWORD prior = 0;
    assert(VirtualProtect(image + (world_offset & ~std::uintptr_t(0xfff)),
                          0x1000, PAGE_READONLY, &prior));
    assert(VirtualProtect(image + (mini_offset & ~std::uintptr_t(0xfff)),
                          0x1000, PAGE_READONLY, &prior));
    xunlu::NativeMapHooks hooks;
    assert(hooks.install(reinterpret_cast<std::uintptr_t>(image)));
    assert(*world != original_world && *mini != original_mini);
    hooks.remove();
    assert(*world == original_world && *mini == original_mini);
    assert(hooks.install(reinterpret_cast<std::uintptr_t>(image)));
    hooks.remove();
    assert(VirtualProtect(image + (world_offset & ~std::uintptr_t(0xfff)),
                          0x1000, PAGE_READWRITE, &prior));
    *world = image + 0x1234;
    assert(!hooks.install(reinterpret_cast<std::uintptr_t>(image)));
    assert(*world == image + 0x1234 && *mini == original_mini);
    *world = original_world;
    image[mini_code] ^= 1;
    assert(!hooks.install(reinterpret_cast<std::uintptr_t>(image)));
    assert(*world == original_world && *mini == original_mini);
    assert(VirtualFree(image, 0, MEM_RELEASE));
}
