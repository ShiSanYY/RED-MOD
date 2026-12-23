#pragma once

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <optional>

namespace xunlu {

struct NativeWorldMapView {
    float center_x;
    float center_z;
    float canvas_width;
    float canvas_height;
    float world_units_per_canvas_unit;
};

// 2976 world-map callback tests object+0xaea before its map-only update.
// A controlled same-process open/closed pair changed this byte 1 -> 0.
// This is an observed visibility candidate; callers must also require a
// validated world-map view and a foreground game window before drawing.
inline std::optional<bool> parse_native_world_map_active(
    const std::uint8_t* object, std::size_t length) {
    if (!object || length <= 0xaea) return std::nullopt;
    const auto value = object[0xaea];
    if (value > 1) return std::nullopt;
    return value == 1;
}

struct NativeMiniMapSample {
    float width;
    float height;
    float center_x;
    float center_y;
    float center_z;
};

struct NativeMiniMapScale {
    NativeMiniMapSample view;
    float canvas_pixels_per_world_unit;
    float map_heading_radians;
};

// Input starts at the 2976 UIGamePlayControlRootMiniMap object+0x300.
// This short range has size and center; scale/rotation need the longer parse.
inline std::optional<NativeMiniMapSample> parse_native_minimap_sample(
    const std::uint8_t* from_300, std::size_t length) {
    if (!from_300 || length < 0x3c) return std::nullopt;
    auto read_float = [&](std::size_t offset) {
        float value;
        std::memcpy(&value, from_300 + offset, sizeof(value));
        return value;
    };
    NativeMiniMapSample sample{read_float(0x28), read_float(0x2c),
                               read_float(0x30), read_float(0x34),
                               read_float(0x38)};
    if (!std::isfinite(sample.width) || !std::isfinite(sample.height) ||
        sample.width < 50 || sample.width > 1000 ||
        sample.height < 50 || sample.height > 1000 ||
        !std::isfinite(sample.center_x) ||
        !std::isfinite(sample.center_y) ||
        !std::isfinite(sample.center_z) ||
        std::abs(sample.center_x) > 100000 ||
        std::abs(sample.center_y) > 100000 ||
        std::abs(sample.center_z) > 100000)
        return std::nullopt;
    return sample;
}

// Input starts at object+0x300 and includes +0x530 and +0x53c. Native code
// writes the negative of +0x530 degrees into the minimap visual rotation;
// the overlay uses the inverse visual rotation, hence positive +0x530.
// The callback multiplies +0x53c by a UI factor into +0x554.
inline std::optional<NativeMiniMapScale> parse_native_minimap_scale(
    const std::uint8_t* from_300, std::size_t length) {
    if (!from_300 || length < 0x240) return std::nullopt;
    const auto view = parse_native_minimap_sample(from_300, length);
    if (!view) return std::nullopt;
    float scale, angle_degrees;
    std::memcpy(&scale, from_300 + 0x23c, sizeof(scale));
    std::memcpy(&angle_degrees, from_300 + 0x230, sizeof(angle_degrees));
    if (!std::isfinite(scale) || scale <= 0.001f || scale > 1000 ||
        !std::isfinite(angle_degrees) || std::abs(angle_degrees) > 360.0f)
        return std::nullopt;
    return NativeMiniMapScale{*view, scale,
                              angle_degrees * 0.01745329251994329577f};
}

// The input is a copied 2976 UIGamePlayControlRootWorldMap byte range
// starting at object+0xa50. The caller must first verify the game build,
// object type and update-callback ownership before copying these bytes.
inline std::optional<NativeWorldMapView> parse_native_world_map_view(
    const std::uint8_t* from_a50, std::size_t length) {
    if (!from_a50 || length < 0x4c) return std::nullopt;
    auto read_float = [&](std::size_t offset) {
        float value;
        std::memcpy(&value, from_a50 + offset, sizeof(value));
        return value;
    };
    NativeWorldMapView view{read_float(0x08), read_float(0x0c),
                            read_float(0x18), read_float(0x1c),
                            read_float(0x48)};
    if (!std::isfinite(view.center_x) || !std::isfinite(view.center_z) ||
        std::abs(view.center_x) > 100000 || std::abs(view.center_z) > 100000 ||
        !std::isfinite(view.canvas_width) || !std::isfinite(view.canvas_height) ||
        view.canvas_width < 100 || view.canvas_width > 10000 ||
        view.canvas_height < 100 || view.canvas_height > 10000 ||
        !std::isfinite(view.world_units_per_canvas_unit) ||
        view.world_units_per_canvas_unit <= 0.001f ||
        view.world_units_per_canvas_unit > 1000)
        return std::nullopt;
    return view;
}

}  // namespace xunlu
