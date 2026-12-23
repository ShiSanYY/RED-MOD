#pragma once

#include "map_projection.hpp"

#include <algorithm>
#include <cmath>
#include <optional>

namespace xunlu {

struct MiniMapView {
    MapPoint world_center;  // game X and Z
    MapPoint screen_center;
    double screen_pixels_per_world_unit;
    double map_heading_radians;
    double screen_radius;
};

inline bool valid_minimap_view(const MiniMapView& view) {
    return std::isfinite(view.world_center.x) &&
           std::isfinite(view.world_center.y) &&
           std::isfinite(view.screen_center.x) &&
           std::isfinite(view.screen_center.y) &&
           std::isfinite(view.screen_pixels_per_world_unit) &&
           view.screen_pixels_per_world_unit > 0 &&
           std::isfinite(view.map_heading_radians) &&
           std::isfinite(view.screen_radius) && view.screen_radius > 0;
}

inline std::optional<MapPoint> project_minimap_point(
    const MiniMapView& view, MapPoint world_xz) {
    if (!valid_minimap_view(view) || !std::isfinite(world_xz.x) ||
        !std::isfinite(world_xz.y)) return std::nullopt;
    const double east = (world_xz.x - view.world_center.x) *
                        view.screen_pixels_per_world_unit;
    const double south = -(world_xz.y - view.world_center.y) *
                         view.screen_pixels_per_world_unit;
    const double sine = std::sin(view.map_heading_radians);
    const double cosine = std::cos(view.map_heading_radians);
    // The native minimap applies the inverse map heading to world offsets.
    const MapPoint result{view.screen_center.x + cosine * east + sine * south,
                          view.screen_center.y - sine * east + cosine * south};
    if (!std::isfinite(result.x) || !std::isfinite(result.y))
        return std::nullopt;
    return result;
}

inline std::optional<MapSegment> clip_minimap_segment(
    const MiniMapView& view, MapSegment line) {
    if (!valid_minimap_view(view) || !std::isfinite(line.first.x) ||
        !std::isfinite(line.first.y) || !std::isfinite(line.last.x) ||
        !std::isfinite(line.last.y)) return std::nullopt;
    const double dx = line.last.x - line.first.x;
    const double dy = line.last.y - line.first.y;
    const double ax = line.first.x - view.screen_center.x;
    const double ay = line.first.y - view.screen_center.y;
    const double quadratic = dx * dx + dy * dy;
    const double radius_sq = view.screen_radius * view.screen_radius;
    if (quadratic == 0) {
        if (ax * ax + ay * ay <= radius_sq) return line;
        return std::nullopt;
    }
    const double half_linear = ax * dx + ay * dy;
    const double constant = ax * ax + ay * ay - radius_sq;
    const double discriminant = half_linear * half_linear - quadratic * constant;
    if (discriminant < 0) {
        if (constant <= 0) return line;
        return std::nullopt;
    }
    const double root = std::sqrt(discriminant);
    const double enter = std::max(0.0, (-half_linear - root) / quadratic);
    const double leave = std::min(1.0, (-half_linear + root) / quadratic);
    if (enter >= leave) return std::nullopt;
    return MapSegment{{line.first.x + enter * dx, line.first.y + enter * dy},
                      {line.first.x + leave * dx, line.first.y + leave * dy}};
}

}  // namespace xunlu
