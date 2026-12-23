#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/screen_route.hpp"

#include <cassert>
#include <cmath>
#include <limits>

int main() {
    using namespace xunlu;
    const MapView view{{-8497.79, -4919.777}, 0.855,
                       {0, 0, 1920, 1080}};
    const auto center = project_map_point(view, view.world_center);
    assert(center && center->x == 960 && center->y == 540);
    const auto east = project_map_point(view, {-8497.79 + 85.5, -4919.777});
    const auto north = project_map_point(view, {-8497.79, -4919.777 + 85.5});
    assert(east && std::abs(east->x - 1060) < 0.001 && east->y == 540);
    assert(north && north->x == 960 && std::abs(north->y - 440) < 0.001);
    const auto clipped = clip_map_segment(view.viewport,
                                          {{-10, 540}, {100, 540}});
    assert(clipped && std::abs(clipped->first.x) < 0.000001 &&
           std::abs(clipped->last.x - 100) < 0.000001);
    assert(!clip_map_segment(view.viewport, {{-10, -10}, {-1, -1}}));
    assert(!project_map_point({view.world_center, 0, view.viewport},
                              view.world_center));
    assert(!project_map_point(view,
                              {std::numeric_limits<double>::quiet_NaN(), 0}));
    assert(!project_map_point({view.world_center, 0.855, {0, 0, 0, 1080}},
                              view.world_center));

    RoadData roads;
    roads.positions = {{{0, 0, 0}, {10, 0, 0}}};
    const RouteResult route{{0, 1}, 0, 1, 5, 0};
    const MapView small{{0, 0}, 1, {0, 0, 40, 40}};
    const auto lines = project_route_lines(
        roads, route, {-5, 0, 0}, {15, 0}, small);
    assert(lines.size() == 3);
    assert(lines[0].style == RouteLineStyle::start_connector);
    assert(lines[1].style == RouteLineStyle::road);
    assert(lines[2].style == RouteLineStyle::goal_connector);
    assert(lines[0].segment.first.x == 15 && lines[0].segment.last.x == 20);
    assert(lines[1].segment.first.x == 20 && lines[1].segment.last.x == 30);
    assert(lines[2].segment.first.x == 30 && lines[2].segment.last.x == 35);
    assert(project_route_lines(roads, route, {-5, 0, 0}, {15, 0},
                               {{0, 0}, 1, {0, 0, 0, 40}}).empty());
    assert(project_route_lines(roads, {}, {-5, 0, 0}, {15, 0}, small).empty());
}
