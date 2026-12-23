#pragma once

#include "native_map_view.hpp"
#include "overlay_bitmap.hpp"
#include "screen_route.hpp"

#include <array>
#include <cmath>

namespace xunlu {

inline bool render_world_route_frame(
    OverlayBitmap& bitmap, const RoadData& roads,
    const RouteResult& route, const std::array<float, 3>& player,
    const std::array<float, 2>& target_xz,
    const NativeWorldMapView& native) {
    if (bitmap.width() < 640 || bitmap.height() < 480 ||
        native.canvas_width < 100 || native.canvas_height < 100 ||
        native.world_units_per_canvas_unit <= 0)
        return false;
    const MapView view{{native.center_x, native.center_z},
                       native.world_units_per_canvas_unit,
                       {0, 0, native.canvas_width, native.canvas_height}};
    const auto lines = project_route_lines(roads, route, player, target_xz, view);
    if (lines.empty()) return false;
    const double x_scale = double(bitmap.width()) / native.canvas_width;
    const double y_scale = double(bitmap.height()) / native.canvas_height;
    if (!std::isfinite(x_scale) || !std::isfinite(y_scale) ||
        x_scale < 0.25 || x_scale > 8 || y_scale < 0.25 || y_scale > 8)
        return false;
    for (const auto& line : lines) {
        const MapSegment screen{
            {line.segment.first.x * x_scale, line.segment.first.y * y_scale},
            {line.segment.last.x * x_scale, line.segment.last.y * y_scale}};
        const bool connector = line.style != RouteLineStyle::road;
        bitmap.draw_line(screen,
                         connector ? OverlayColor{255, 255, 255, 230}
                                   : OverlayColor{0, 235, 255, 235},
                         connector ? 2.0 : 3.0, connector);
    }
    return true;
}

}  // namespace xunlu
