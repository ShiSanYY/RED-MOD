#pragma once

#include "road_data.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <utility>
#include <vector>

namespace xunlu {

struct RouteResult {
    std::vector<std::size_t> nodes;
    std::size_t start_vertex = 0;
    std::size_t goal_vertex = 0;
    double start_connector_metres = 0;
    double goal_connector_metres = 0;
};

inline std::vector<std::pair<double, std::size_t>> nearest_vertices(
    const RoadData& roads, const std::array<float, 3>& position,
    double max_distance, std::size_t limit = 32, bool horizontal_only = false) {
    std::vector<std::pair<double, std::size_t>> candidates;
    if (!std::isfinite(max_distance) || max_distance < 0 ||
        !std::all_of(position.begin(), position.end(),
                     [](float value) { return std::isfinite(value); }))
        return candidates;
    const double maximum_squared = max_distance * max_distance;
    for (std::size_t node = 0; node < roads.positions.size(); ++node) {
        double squared = 0;
        for (int axis = 0; axis < 3; ++axis) {
            if (horizontal_only && axis == 1) continue;
            const double delta = double(roads.positions[node][axis]) - position[axis];
            squared += delta * delta;
        }
        if (squared <= maximum_squared) candidates.emplace_back(squared, node);
    }
    const auto count = std::min(limit, candidates.size());
    std::partial_sort(candidates.begin(), candidates.begin() + count,
                      candidates.end());
    candidates.resize(count);
    return candidates;
}

// Map destination events may carry an unknown height (observed as zero in
// 2976). The current position remains height-aware; the map goal is X/Z only.
inline RouteResult route_to_map_destination(const RoadData& roads,
    const std::array<float, 3>& current, const std::array<float, 2>& target_xz,
    double maximum_start_metres, double maximum_goal_metres) {
    RouteResult result;
    if (roads.positions.size() != roads.graph.size() ||
        roads.components.size() != roads.graph.size()) return result;
    const auto starts = nearest_vertices(roads, current, maximum_start_metres);
    const std::array<float, 3> target{target_xz[0], 0, target_xz[1]};
    const auto goals = nearest_vertices(roads, target, maximum_goal_metres,
                                        32, true);
    for (const auto& [goal_squared, goal] : goals) {
        for (const auto& [start_squared, start] : starts) {
            if (roads.components[start] != roads.components[goal]) continue;
            result.nodes = shortest_path(roads.graph, start, goal);
            if (result.nodes.empty()) continue;
            result.start_vertex = start;
            result.goal_vertex = goal;
            result.start_connector_metres = std::sqrt(start_squared);
            result.goal_connector_metres = std::sqrt(goal_squared);
            return result;
        }
    }
    return result;
}

inline RouteResult route_between_positions(const RoadData& roads,
    const std::array<float, 3>& current, const std::array<float, 3>& target,
    double maximum_connector_metres) {
    RouteResult result;
    if (roads.positions.size() != roads.graph.size() ||
        roads.components.size() != roads.graph.size()) return result;
    const auto starts = nearest_vertices(roads, current, maximum_connector_metres);
    const auto goals = nearest_vertices(roads, target, maximum_connector_metres);
    for (const auto& [goal_squared, goal] : goals) {
        for (const auto& [start_squared, start] : starts) {
            if (roads.components[start] != roads.components[goal]) continue;
            result.nodes = shortest_path(roads.graph, start, goal);
            if (result.nodes.empty()) continue;
            result.start_vertex = start;
            result.goal_vertex = goal;
            result.start_connector_metres = std::sqrt(start_squared);
            result.goal_connector_metres = std::sqrt(goal_squared);
            return result;
        }
    }
    return result;
}

}  // namespace xunlu
