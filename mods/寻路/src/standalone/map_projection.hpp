#pragma once

#include <cmath>
#include <optional>

namespace xunlu {

struct MapPoint { double x, y; };
struct MapRect { double left, top, width, height; };
struct MapView {
    MapPoint world_center;  // game X and Z
    double world_units_per_pixel;
    MapRect viewport;
};
struct MapSegment { MapPoint first, last; };

inline bool valid_map_view(const MapView& view) {
    return std::isfinite(view.world_center.x) &&
           std::isfinite(view.world_center.y) &&
           std::isfinite(view.world_units_per_pixel) &&
           view.world_units_per_pixel > 0 &&
           std::isfinite(view.viewport.left) &&
           std::isfinite(view.viewport.top) &&
           std::isfinite(view.viewport.width) &&
           std::isfinite(view.viewport.height) &&
           view.viewport.width > 0 && view.viewport.height > 0;
}

// Game X grows right on the world map; game Z grows up on the screen.
inline std::optional<MapPoint> project_map_point(const MapView& view,
                                                   MapPoint world_xz) {
    if (!valid_map_view(view) || !std::isfinite(world_xz.x) ||
        !std::isfinite(world_xz.y)) return std::nullopt;
    const double mid_x = view.viewport.left + view.viewport.width / 2;
    const double mid_y = view.viewport.top + view.viewport.height / 2;
    MapPoint screen{mid_x + (world_xz.x - view.world_center.x) /
                             view.world_units_per_pixel,
                    mid_y - (world_xz.y - view.world_center.y) /
                             view.world_units_per_pixel};
    if (!std::isfinite(screen.x) || !std::isfinite(screen.y))
        return std::nullopt;
    return screen;
}

// Clip in screen space before submitting a line to the renderer.
inline std::optional<MapSegment> clip_map_segment(const MapRect& rect,
                                                   MapSegment line) {
    const double x0 = rect.left, x1 = rect.left + rect.width;
    const double y0 = rect.top, y1 = rect.top + rect.height;
    if (!std::isfinite(x0) || !std::isfinite(x1) ||
        !std::isfinite(y0) || !std::isfinite(y1) ||
        rect.width <= 0 || rect.height <= 0 ||
        !std::isfinite(line.first.x) || !std::isfinite(line.first.y) ||
        !std::isfinite(line.last.x) || !std::isfinite(line.last.y))
        return std::nullopt;
    const double dx = line.last.x - line.first.x;
    const double dy = line.last.y - line.first.y;
    double enter = 0, leave = 1;
    auto bound = [&](double p, double q) {
        if (p == 0) return q >= 0;
        const double t = q / p;
        if (p < 0) {
            if (t > leave) return false;
            if (t > enter) enter = t;
        } else {
            if (t < enter) return false;
            if (t < leave) leave = t;
        }
        return true;
    };
    if (!bound(-dx, line.first.x - x0) ||
        !bound(dx, x1 - line.first.x) ||
        !bound(-dy, line.first.y - y0) ||
        !bound(dy, y1 - line.first.y)) return std::nullopt;
    return MapSegment{{line.first.x + enter * dx, line.first.y + enter * dy},
                      {line.first.x + leave * dx, line.first.y + leave * dy}};
}

}  // namespace xunlu
