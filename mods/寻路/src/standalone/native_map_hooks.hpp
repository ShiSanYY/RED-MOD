#pragma once

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <atomic>
#include <array>
#include <cstdint>

namespace xunlu {

using MapUpdate = void(*)(void*, float);

struct MapObjectObservation {
    std::atomic<std::uintptr_t> object{0};
    std::atomic<std::uint64_t> tick_ms{0};
};

class NativeMapHooks {
public:
    NativeMapHooks() = default;
    NativeMapHooks(const NativeMapHooks&) = delete;
    NativeMapHooks& operator=(const NativeMapHooks&) = delete;

    bool install(std::uintptr_t game_base) {
        if (active_ || !game_base || current_) return false;
        auto* world = reinterpret_cast<void**>(game_base + 0x5670068);
        auto* mini = reinterpret_cast<void**>(game_base + 0x5674f18);
        void* const world_original = reinterpret_cast<void*>(game_base + 0xda8f60);
        void* const mini_original = reinterpret_cast<void*>(game_base + 0xe13cf0);
        // An unknown ASI owns the slot: fail closed instead of chaining it.
        if (*world != world_original || *mini != mini_original) return false;
        if (!unmodified_callbacks(world_original, mini_original)) return false;
        current_ = this;
        world_original_ = reinterpret_cast<MapUpdate>(world_original);
        mini_original_ = reinterpret_cast<MapUpdate>(mini_original);
        if (!replace(world, world_original, reinterpret_cast<void*>(&world_callback))) {
            current_ = nullptr;
            return false;
        }
        if (!replace(mini, mini_original, reinterpret_cast<void*>(&mini_callback))) {
            replace(world, reinterpret_cast<void*>(&world_callback), world_original);
            current_ = nullptr;
            return false;
        }
        world_slot_ = world;
        mini_slot_ = mini;
        active_ = true;
        return true;
    }

    void remove() {
        if (!active_) return;
        replace(world_slot_, reinterpret_cast<void*>(&world_callback),
                reinterpret_cast<void*>(world_original_));
        replace(mini_slot_, reinterpret_cast<void*>(&mini_callback),
                reinterpret_cast<void*>(mini_original_));
        active_ = false;
        current_ = nullptr;
    }

    MapObjectObservation world;
    MapObjectObservation mini;

private:
    static bool unmodified_callbacks(void* world, void* mini) {
        constexpr std::array<std::uint8_t, 24> world_bytes{
            0x48,0x8b,0xc4,0x48,0x89,0x58,0x08,0x48,
            0x89,0x68,0x10,0x56,0x57,0x41,0x56,0x48,
            0x81,0xec,0xd0,0x00,0x00,0x00,0xc5,0xf8};
        constexpr std::array<std::uint8_t, 24> mini_bytes{
            0x48,0x8b,0xc4,0x48,0x89,0x58,0x08,0x55,
            0x56,0x57,0x41,0x54,0x41,0x55,0x41,0x56,
            0x41,0x57,0x48,0x8d,0xa8,0x08,0xff,0xff};
        std::array<std::uint8_t, 24> actual{};
        SIZE_T count = 0;
        if (!ReadProcessMemory(GetCurrentProcess(), world, actual.data(),
                               actual.size(), &count) || count != actual.size() ||
            actual != world_bytes) return false;
        if (!ReadProcessMemory(GetCurrentProcess(), mini, actual.data(),
                               actual.size(), &count) || count != actual.size() ||
            actual != mini_bytes) return false;
        return true;
    }
    static bool replace(void** slot, void* expected, void* next) {
        if (!slot || *slot != expected) return false;
        DWORD previous = 0;
        if (!VirtualProtect(slot, sizeof(void*), PAGE_READWRITE, &previous))
            return false;
        const bool matched = InterlockedCompareExchangePointer(
            slot, next, expected) == expected;
        DWORD unused = 0;
        const bool restored = VirtualProtect(slot, sizeof(void*), previous, &unused) != 0;
        return matched && restored;
    }
    static void world_callback(void* object, float delta) {
        auto* self = current_;
        if (!self) return;
        self->world_original_(object, delta);
        self->world.object.store(reinterpret_cast<std::uintptr_t>(object),
                                 std::memory_order_release);
        self->world.tick_ms.store(GetTickCount64(), std::memory_order_release);
    }
    static void mini_callback(void* object, float delta) {
        auto* self = current_;
        if (!self) return;
        self->mini_original_(object, delta);
        self->mini.object.store(reinterpret_cast<std::uintptr_t>(object),
                                std::memory_order_release);
        self->mini.tick_ms.store(GetTickCount64(), std::memory_order_release);
    }

    void** world_slot_ = nullptr;
    void** mini_slot_ = nullptr;
    MapUpdate world_original_ = nullptr;
    MapUpdate mini_original_ = nullptr;
    bool active_ = false;
    inline static NativeMapHooks* current_ = nullptr;
};

}  // namespace xunlu
