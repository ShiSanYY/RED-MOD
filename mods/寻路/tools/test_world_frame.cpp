#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/world_frame.hpp"

#include <cassert>
#include <cmath>
#include <fstream>
#include <iterator>
#include <vector>

int main(int argc, char** argv) {
    assert(argc == 3);
    xunlu::RoadData roads;
    assert(xunlu::load_road_data(argv[1], roads));
    std::ifstream input(argv[2], std::ios::binary);
    const std::vector<std::uint8_t> sample{
        std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>()};
    assert(sample.size() == 0x60);
    const auto native = xunlu::parse_native_world_map_view(sample.data(), sample.size());
    assert(native);
    const std::array<float, 3> player{-10899.360f, 900.467f, 435.195f};
    const std::array<float, 2> target{-10544.634f, 266.332f};
    const auto route = xunlu::route_to_map_destination(
        roads, player, target, 200, 250);
    assert(!route.nodes.empty());
    const xunlu::MapView view{{native->center_x, native->center_z},
                              native->world_units_per_canvas_unit,
                              {0, 0, native->canvas_width, native->canvas_height}};
    const auto lines = xunlu::project_route_lines(roads, route, player, target, view);
    bool road = false, start = false, goal = false;
    for (const auto& line : lines) {
        road |= line.style == xunlu::RouteLineStyle::road;
        start |= line.style == xunlu::RouteLineStyle::start_connector;
        goal |= line.style == xunlu::RouteLineStyle::goal_connector;
    }
    assert(road && start && goal);
    xunlu::OverlayBitmap image(2560, 1440);
    assert(xunlu::render_world_route_frame(image, roads, route, player, target,
                                           *native));
    std::size_t visible_pixels = 0;
    for (auto pixel : image.pixels())
        if (pixel >> 24) ++visible_pixels;
    assert(visible_pixels > 100);
    assert(!xunlu::render_world_route_frame(
        image, roads, {}, player, target, *native));
}
