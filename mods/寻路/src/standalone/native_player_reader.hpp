#pragma once

#include "native_target_reader.hpp"

#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <optional>

namespace xunlu {

struct NativePlayerPosition {
    std::array<float, 3> world;
    std::uint32_t entity;
};

inline std::optional<NativePlayerPosition> read_native_player_2976(
    std::uintptr_t game_base, bool verified_game_build,
    const NativeMemoryReader& memory) {
    if (!verified_game_build || !game_base || !memory.read) return std::nullopt;
    auto read = [&](std::uintptr_t address, auto& value) {
        return memory.read(memory.context, address, &value, sizeof(value));
    };
    auto pointer = [&](std::uintptr_t address) -> std::optional<std::uintptr_t> {
        std::uintptr_t value = 0;
        if (!read(address, value) || !plausible_game_pointer(value))
            return std::nullopt;
        return value;
    };
    auto typed = [&](std::uintptr_t object, std::uintptr_t vtable_rva) {
        std::uintptr_t vtable = 0;
        return read(object, vtable) && vtable == game_base + vtable_rva;
    };
    const auto client_root = pointer(game_base + 0x6d694f8);
    if (!client_root) return std::nullopt;
    const auto client_manager = pointer(*client_root + 8);
    if (!client_manager) return std::nullopt;
    const auto client_user = pointer(*client_manager + 0x58);
    if (!client_user || !typed(*client_user, 0x55b59f0)) return std::nullopt;
    std::uint32_t entity = 0;
    if (!read(*client_user + 0x60, entity) || !entity) return std::nullopt;

    const auto manager_root = pointer(game_base + 0x6d69500);
    if (!manager_root) return std::nullopt;
    const auto manager = pointer(*manager_root + 8);
    if (!manager || !typed(*manager, 0x5b25988)) return std::nullopt;
    std::array<std::uint32_t, 2> counts{};
    if (!read(*manager + 0x98, counts) || counts[0] == 0 ||
        counts[0] > 100000 || counts[1] == 0) return std::nullopt;
    const auto table = pointer(*manager + 0xa8);
    const auto values = pointer(*manager + 0xb0);
    if (!table || !values) return std::nullopt;
    const std::uint32_t key = entity & 0xfffff;
    const auto bucket = *table + (key % counts[0]) * 0x100ULL;
    std::uint32_t count = 0;
    if (!read(bucket, count) || count > 31) return std::nullopt;
    std::uintptr_t server_user = 0;
    for (std::uint32_t index = 0; index < count; ++index) {
        std::array<std::uint32_t, 2> entry{};
        if (!read(bucket + 8 + index * 8, entry)) return std::nullopt;
        if (entry[0] != key) continue;
        if (entry[1] > 100000 || server_user) return std::nullopt;
        const auto node = pointer(*values + entry[1] * 8ULL);
        if (!node) return std::nullopt;
        std::uint32_t node_key = 0;
        if (!read(*node + 4, node_key) || node_key != key) return std::nullopt;
        const auto candidate = pointer(*node + 8);
        if (!candidate) return std::nullopt;
        server_user = *candidate;
    }
    if (!server_user || !typed(server_user, 0x5b257a8)) return std::nullopt;
    std::uint32_t confirmed = 0;
    if (!read(server_user + 0x60, confirmed) || confirmed != entity)
        return std::nullopt;
    const auto actor = pointer(server_user + 0xd0);
    if (!actor || !typed(*actor, 0x5b1e2b0)) return std::nullopt;
    const auto components = pointer(*actor + 0x68);
    if (!components) return std::nullopt;
    const auto transform = pointer(*components + 0x1a0);
    if (!transform || !typed(*transform, 0x5b2cf60)) return std::nullopt;
    std::array<std::uint8_t, 44> first{}, second{};
    if (!read(*transform + 0x98, first) ||
        !read(*transform + 0x98, second) || first != second)
        return std::nullopt;
    std::array<float, 3> local{};
    std::array<std::int16_t, 2> tile{};
    std::memcpy(local.data(), first.data() + 0x1c, sizeof(local));
    std::memcpy(tile.data(), first.data() + 0x28, sizeof(tile));
    NativePlayerPosition result{{local[0] + tile[0] * 1000.0f,
                                 local[1],
                                 local[2] + tile[1] * 1000.0f}, entity};
    for (float value : result.world)
        if (!std::isfinite(value) || std::abs(value) > 1000000.0f)
            return std::nullopt;
    return result;
}

}  // namespace xunlu
