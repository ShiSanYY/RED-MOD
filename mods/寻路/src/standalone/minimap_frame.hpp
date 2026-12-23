#pragma once

#include "native_map_view.hpp"
#include "overlay_bitmap.hpp"
#include "screen_route.hpp"

#include <array>
#include <cmath>

namespace xunlu {

// The current 2976 session and the user's accepted 2949 route log both use
// this 2560x1440 HUD layout. Other layouts stay hidden until measured.
inline bool render_minimap_route_frame(
    OverlayBitmap& bitmap, const RoadData& roads,
    const RouteResult& route, const std::array<float, 3>& player,
    const std::array<float, 2>& target_xz,
    const NativeMiniMapScale& native) {
    if (bitmap.width() != 2560 || bitmap.height() != 1440 ||
        std::abs(native.view.width - 266.67f) > 1.0f ||
        std::abs(native.view.height - 266.67f) > 1.0f ||
        !std::isfinite(native.map_heading_radians) ||
        native.canvas_pixels_per_world_unit <= 0) return false;
    const MiniMapView view{
        {native.view.center_x, native.view.center_z},
        {200.0, 1260.0},
        double(native.canvas_pixels_per_world_unit) * (2560.0 / 1920.0),
        native.map_heading_radians,
        native.view.width / 2.0};
    const auto lines = project_minimap_route_lines(
        roads, route, player, target_xz, view);
    if (lines.empty()) return false;
    const MapPoint center = view.screen_center;
    for (const auto& line : lines) {
        const bool connector = line.style != RouteLineStyle::road;
        bitmap.draw_line(line.segment,
                         connector ? OverlayColor{255, 255, 255, 230}
                                   : OverlayColor{0, 235, 255, 235},
                         connector ? 2.0 : 3.0, connector,
                         &center, view.screen_radius);
    }
    return true;
}

}  // namespace xunlu
