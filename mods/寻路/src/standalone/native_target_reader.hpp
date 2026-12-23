#pragma once

#include "native_target_event.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <optional>

namespace xunlu {

struct NativeMemoryReader {
    void* context;
    bool (*read)(void* context, std::uintptr_t address,
                 void* destination, std::size_t size);
};

inline bool plausible_game_pointer(std::uintptr_t address) {
    return address >= 0x0000010000000000ULL &&
           address < 0x0000800000000000ULL;
}

inline std::optional<NativeTargetEventSample> read_native_map_destination_2976(
    std::uintptr_t game_base, bool verified_game_build,
    const NativeMemoryReader& memory) {
    constexpr std::uintptr_t global_rva = 0x6d691e8;
    constexpr std::uintptr_t state_offset = 0xa8;
    if (!verified_game_build || !game_base || !memory.read ||
        game_base > UINTPTR_MAX - global_rva) return std::nullopt;

    auto read_pointer = [&](std::uintptr_t address) -> std::optional<std::uintptr_t> {
        std::uintptr_t value = 0;
        if (!memory.read(memory.context, address, &value, sizeof(value)))
            return std::nullopt;
        return value;
    };

    const auto root = read_pointer(game_base + global_rva);
    if (!root || !plausible_game_pointer(*root)) return std::nullopt;
    const auto record = read_pointer(*root + state_offset);
    if (!record || !plausible_game_pointer(*record)) return std::nullopt;

    std::array<std::uint8_t, 0x3d> first{}, second{};
    if (!memory.read(memory.context, *record, first.data(), first.size()) ||
        !memory.read(memory.context, *record, second.data(), second.size()) ||
        first != second ||
        read_pointer(game_base + global_rva) != root ||
        read_pointer(*root + state_offset) != record)
        return std::nullopt;

    const auto sample = parse_native_target_event(first.data(), first.size());
    if (!sample || sample->event_type != 21) return std::nullopt;
    return sample;
}

}  // namespace xunlu
