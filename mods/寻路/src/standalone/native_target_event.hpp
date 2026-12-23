#pragma once

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <optional>

namespace xunlu {

struct NativeTargetEventSample {
    std::uint8_t event_type;
    std::array<float, 3> position;
    bool active;
};

// Input is a stable, copied 0x3d-byte 2976 game target-state record.
// The caller must verify game SHA, native pointer chain, and repeat-read
// stability. For map destination event type 21, byte +0x3c was 1 with a
// destination and 0 after the native target-cleared event on build 2976.
inline std::optional<NativeTargetEventSample> parse_native_target_event(
    const std::uint8_t* bytes, std::size_t length) {
    if (!bytes || length != 0x3d) return std::nullopt;
    if (bytes[0x3c] > 1) return std::nullopt;
    NativeTargetEventSample sample{bytes[8], {}, bytes[0x3c] == 1};
    std::memcpy(sample.position.data(), bytes + 0x20, 12);
    for (float coordinate : sample.position)
        if (!std::isfinite(coordinate) || std::abs(coordinate) > 100000)
            return std::nullopt;
    return sample;
}

}  // namespace xunlu
