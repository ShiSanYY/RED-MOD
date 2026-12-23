#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/minimap_frame.hpp"

#include <cassert>

int main(int argc, char** argv) {
    assert(argc == 2);
    xunlu::RoadData roads;
    assert(xunlu::load_road_data(argv[1], roads));
    const std::array<float, 3> player{-10899.360f, 900.467f, 435.195f};
    const std::array<float, 2> target{-10544.634f, 266.332f};
    const auto route = xunlu::route_to_map_destination(
        roads, player, target, 200, 250);
    assert(!route.nodes.empty());
    const xunlu::NativeMiniMapScale native{
        {266.66998f, 266.66998f, player[0], player[1], player[2]},
        3.333375f, -2.390645f};
    xunlu::OverlayBitmap image(2560, 1440);
    assert(xunlu::render_minimap_route_frame(
        image, roads, route, player, target, native));
    std::size_t visible = 0;
    for (std::size_t y = 0; y < 1440; ++y)
        for (std::size_t x = 0; x < 2560; ++x)
            if (image.pixels()[y * 2560 + x] >> 24) {
                ++visible;
                const double dx = double(x) - 200;
                const double dy = double(y) - 1260;
                assert(dx * dx + dy * dy < 135.0 * 135.0);
            }
    assert(visible > 10);
    xunlu::OverlayBitmap wrong_size(1920, 1080);
    assert(!xunlu::render_minimap_route_frame(
        wrong_size, roads, route, player, target, native));
}
