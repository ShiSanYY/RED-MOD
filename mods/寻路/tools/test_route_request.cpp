#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/screen_route.hpp"

#include <cassert>
#include <limits>
#include <vector>

int main(int argc, char** argv) {
    assert(argc == 2);
    xunlu::RoadData small;
    small.positions = {{{0, 0, 0}, {5, 0, 0}, {10, 0, 0}, {0.1f, 0, 0}}};
    small.graph = {{{1, 5}}, {{0, 5}, {2, 5}}, {{1, 5}}, {}};
    small.components = {0, 0, 0, 1};
    const auto routed = xunlu::route_between_positions(
        small, {0.1f, 0, 0}, {10, 0, 0}, 12);
    assert((routed.nodes == std::vector<std::size_t>{0, 1, 2}));
    assert(routed.start_vertex == 0 && routed.goal_vertex == 2);
    assert(xunlu::route_between_positions(
        small, {0, 0, 0}, {100, 0, 0}, 5).nodes.empty());
    assert(xunlu::route_between_positions(
        small, {std::numeric_limits<float>::quiet_NaN(), 0, 0},
        {10, 0, 0}, 12).nodes.empty());

    xunlu::RoadData actual;
    assert(xunlu::load_road_data(argv[1], actual));
    const auto real = xunlu::route_between_positions(
        actual, actual.positions[42538], actual.positions[727], 0.01);
    assert(!real.nodes.empty());
    assert(real.start_connector_metres < 0.01 && real.goal_connector_metres < 0.01);

    // A native map target reports Y=0 even when the road is elevated.
    const auto map_target = xunlu::route_to_map_destination(
        actual, actual.positions[42538],
        {actual.positions[727][0], actual.positions[727][2]}, 0.01, 0.01);
    assert(!map_target.nodes.empty());
    assert(map_target.goal_vertex == 727);
    const auto saved_scene = xunlu::route_to_map_destination(
        actual, {-10899.36f, 900.467f, 435.195f},
        {-10544.634f, 266.332f}, 150, 50);
    assert(!saved_scene.nodes.empty());
    assert(saved_scene.start_connector_metres < 150);
    assert(saved_scene.goal_connector_metres < 50);
    const auto projected = xunlu::project_route_lines(
        actual, saved_scene, {-10899.36f, 900.467f, 435.195f},
        {-10544.634f, 266.332f},
        {{-10899.36, 435.195}, 0.855, {0, 0, 1920, 1080}});
    assert(!projected.empty());
    assert(projected.front().style == xunlu::RouteLineStyle::start_connector);
    assert(projected.back().style == xunlu::RouteLineStyle::goal_connector);
    assert(projected.size() > 1);
    assert(xunlu::route_to_map_destination(
        actual, actual.positions[42538],
        {std::numeric_limits<float>::quiet_NaN(), 0}, 1, 1).nodes.empty());

    // The saved 2976 destination is over 200 m from the current main-road
    // graph. A strict limit still rejects it; an explicitly permitted dashed
    // final connector can then reach the marker without claiming walkability.
    const auto offroad_goal = xunlu::route_to_map_destination(
        actual, {-10897.237f, 900.502f, 435.977f},
        {-10802.474f, 730.576f}, 150, 50);
    assert(offroad_goal.nodes.empty());
    const auto road_only_approximation = xunlu::route_to_map_destination(
        actual, {-10897.237f, 900.502f, 435.977f},
        {-10802.474f, 730.576f}, 150, 250);
    assert(!road_only_approximation.nodes.empty());
    assert(road_only_approximation.goal_connector_metres > 200);
    const auto current_lines = xunlu::project_route_lines(
        actual, road_only_approximation,
        {-10897.237f, 900.502f, 435.977f},
        {-10802.474f, 730.576f},
        {{-10897.237, 435.977}, 1.772928, {0, 0, 1920, 1080}});
    assert(!current_lines.empty());
    assert(current_lines.front().style == xunlu::RouteLineStyle::start_connector);
    assert(current_lines.back().style == xunlu::RouteLineStyle::goal_connector);
    assert(xunlu::project_route_lines(
        actual, {}, {-10897.237f, 900.502f, 435.977f},
        {-10802.474f, 730.576f},
        {{-10897.237, 435.977}, 1.772928, {0, 0, 1920, 1080}}).empty());
}
