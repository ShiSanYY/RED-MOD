#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/screen_route.hpp"

#include <cassert>
#include <cmath>
#include <limits>

int main(int argc, char** argv) {
    assert(argc == 2);
    xunlu::RoadData roads;
    assert(xunlu::load_road_data(argv[1], roads));
    assert(roads.positions.size() > 41626);
    const auto& start = roads.positions[41626];
    const xunlu::MiniMapView saved{{-10899.36, 435.195}, {200, 1260},
                                   4.4445, -2.390645, 133.33};
    const auto point = xunlu::project_minimap_point(
        saved, {start[0], start[2]});
    // The independent 2976 road point replays a successful 2949 native
    // projection log whose first displayed route point was (-11.43,895.74).
    assert(point && std::abs(point->x + 11.43) < 0.01);
    assert(std::abs(point->y - 895.74) < 0.01);
    const auto marker = xunlu::project_minimap_point(
        saved, saved.world_center);
    assert(marker && marker->x == 200 && marker->y == 1260);
    const auto clipped = xunlu::clip_minimap_segment(
        saved, {*marker, *point});
    assert(clipped && clipped->first.x == marker->x);
    assert(std::abs(std::hypot(clipped->last.x - 200,
                               clipped->last.y - 1260) - 133.33) < 0.001);
    assert(!xunlu::clip_minimap_segment(
        saved, {{500, 500}, {600, 600}}));
    auto bad = saved;
    bad.map_heading_radians = std::numeric_limits<double>::quiet_NaN();
    assert(!xunlu::project_minimap_point(bad, {start[0], start[2]}));

    xunlu::RoadData small;
    small.positions = {{{0, 0, 0}, {10, 0, 0}}};
    const xunlu::RouteResult route{{0, 1}, 0, 1, 5, 5};
    const xunlu::MiniMapView mini{{0, 0}, {100, 100}, 4, 0, 80};
    const auto lines = xunlu::project_minimap_route_lines(
        small, route, {-5, 0, 0}, {15, 0}, mini);
    assert(lines.size() == 3);
    assert(lines[0].style == xunlu::RouteLineStyle::start_connector);
    assert(lines[1].style == xunlu::RouteLineStyle::road);
    assert(lines[2].style == xunlu::RouteLineStyle::goal_connector);
    assert(lines[0].segment.first.x == 80 && lines[0].segment.last.x == 100);
    assert(lines[2].segment.first.x == 140 && lines[2].segment.last.x == 160);
    assert(xunlu::project_minimap_route_lines(
        small, {}, {-5, 0, 0}, {15, 0}, mini).empty());
}
