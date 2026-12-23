#pragma once

#include "map_projection.hpp"
#include "minimap_projection.hpp"
#include "route_request.hpp"

#include <array>
#include <cmath>
#include <vector>

namespace xunlu {

enum class RouteLineStyle { road, start_connector, goal_connector };
struct RouteScreenLine {
    MapSegment segment;
    RouteLineStyle style;
};

inline std::vector<RouteScreenLine> project_route_lines(
    const RoadData& roads, const RouteResult& route,
    const std::array<float, 3>& player,
    const std::array<float, 2>& target_xz, const MapView& view) {
    std::vector<RouteScreenLine> lines;
    if (!valid_map_view(view) || route.nodes.empty() ||
        !std::isfinite(player[0]) || !std::isfinite(player[2]) ||
        !std::isfinite(target_xz[0]) || !std::isfinite(target_xz[1]) ||
        route.nodes.front() != route.start_vertex ||
        route.nodes.back() != route.goal_vertex) return lines;
    for (std::size_t node : route.nodes)
        if (node >= roads.positions.size()) return {};

    auto append = [&](MapPoint from, MapPoint to, RouteLineStyle style) {
        const auto a = project_map_point(view, from);
        const auto b = project_map_point(view, to);
        if (!a || !b) return;
        const auto visible = clip_map_segment(view.viewport, {*a, *b});
        if (!visible) return;
        const double dx = visible->last.x - visible->first.x;
        const double dy = visible->last.y - visible->first.y;
        if (dx * dx + dy * dy > 0.000001)
            lines.push_back({*visible, style});
    };
    const auto road_xz = [&](std::size_t node) {
        const auto& point = roads.positions[node];
        return MapPoint{point[0], point[2]};
    };
    append({player[0], player[2]}, road_xz(route.start_vertex),
           RouteLineStyle::start_connector);
    for (std::size_t index = 1; index < route.nodes.size(); ++index)
        append(road_xz(route.nodes[index - 1]), road_xz(route.nodes[index]),
               RouteLineStyle::road);
    append(road_xz(route.goal_vertex), {target_xz[0], target_xz[1]},
           RouteLineStyle::goal_connector);
    return lines;
}

inline std::vector<RouteScreenLine> project_minimap_route_lines(
    const RoadData& roads, const RouteResult& route,
    const std::array<float, 3>& player,
    const std::array<float, 2>& target_xz, const MiniMapView& view) {
    std::vector<RouteScreenLine> lines;
    if (!valid_minimap_view(view) || route.nodes.empty() ||
        !std::isfinite(player[0]) || !std::isfinite(player[2]) ||
        !std::isfinite(target_xz[0]) || !std::isfinite(target_xz[1]) ||
        route.nodes.front() != route.start_vertex ||
        route.nodes.back() != route.goal_vertex) return lines;
    for (std::size_t node : route.nodes)
        if (node >= roads.positions.size()) return {};

    auto append = [&](MapPoint from, MapPoint to, RouteLineStyle style) {
        const auto a = project_minimap_point(view, from);
        const auto b = project_minimap_point(view, to);
        if (!a || !b) return;
        const auto visible = clip_minimap_segment(view, {*a, *b});
        if (!visible) return;
        const double dx = visible->last.x - visible->first.x;
        const double dy = visible->last.y - visible->first.y;
        if (dx * dx + dy * dy > 0.000001)
            lines.push_back({*visible, style});
    };
    const auto road_xz = [&](std::size_t node) {
        const auto& point = roads.positions[node];
        return MapPoint{point[0], point[2]};
    };
    append({player[0], player[2]}, road_xz(route.start_vertex),
           RouteLineStyle::start_connector);
    for (std::size_t index = 1; index < route.nodes.size(); ++index)
        append(road_xz(route.nodes[index - 1]), road_xz(route.nodes[index]),
               RouteLineStyle::road);
    append(road_xz(route.goal_vertex), {target_xz[0], target_xz[1]},
           RouteLineStyle::goal_connector);
    return lines;
}

}  // namespace xunlu
