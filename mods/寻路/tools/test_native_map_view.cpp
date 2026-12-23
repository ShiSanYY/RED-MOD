#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/native_map_view.hpp"
#include "../src/standalone/map_projection.hpp"

#include <cassert>
#include <cmath>
#include <fstream>
#include <iterator>
#include <limits>
#include <vector>

int main(int argc, char** argv) {
    assert(argc == 5);
    std::ifstream input(argv[1], std::ios::binary);
    const std::vector<std::uint8_t> sample{
        std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>()};
    assert(sample.size() == 0x60);
    const auto view = xunlu::parse_native_world_map_view(sample.data(), sample.size());
    assert(view);
    assert(std::abs(view->center_x + 10897.361328f) < 0.01f);
    assert(std::abs(view->center_z - 436.070862f) < 0.01f);
    assert(view->canvas_width == 1920 && view->canvas_height == 1080);
    assert(std::abs(view->world_units_per_canvas_unit - 1.772928f) < 0.00001f);
    const xunlu::MapView projected{{view->center_x, view->center_z},
                                   view->world_units_per_canvas_unit,
                                   {0, 0, view->canvas_width, view->canvas_height}};
    const auto center = xunlu::project_map_point(
        projected, {view->center_x, view->center_z});
    assert(center && center->x == 960 && center->y == 540);
    const auto east = xunlu::project_map_point(
        projected, {view->center_x + view->world_units_per_canvas_unit * 100,
                    view->center_z});
    assert(east && std::abs(east->x - 1060) < 0.01);
    const auto verify_native_correspondence = [](const std::vector<std::uint8_t>& bytes) {
        const auto native = xunlu::parse_native_world_map_view(bytes.data(), bytes.size());
        assert(native);
        float pixel_x, pixel_y, world_x, world_z;
        std::memcpy(&pixel_x, bytes.data() + 0x38, 4);
        std::memcpy(&pixel_y, bytes.data() + 0x3c, 4);
        std::memcpy(&world_x, bytes.data() + 0x40, 4);
        std::memcpy(&world_z, bytes.data() + 0x44, 4);
        const xunlu::MapView native_view{{native->center_x, native->center_z},
                                          native->world_units_per_canvas_unit,
                                          {0, 0, native->canvas_width,
                                           native->canvas_height}};
        const auto point = xunlu::project_map_point(native_view, {world_x, world_z});
        assert(point && std::abs(point->x - pixel_x) < 0.001);
        assert(std::abs(point->y - pixel_y) < 0.001);
    };
    verify_native_correspondence(sample);
    std::ifstream second_input(argv[2], std::ios::binary);
    const std::vector<std::uint8_t> second{
        std::istreambuf_iterator<char>(second_input), std::istreambuf_iterator<char>()};
    assert(second.size() == 0x60);
    verify_native_correspondence(second);
    assert(!xunlu::parse_native_world_map_view(sample.data(), 0x4b));
    auto invalid = sample;
    const float zero = 0;
    std::memcpy(invalid.data() + 0x48, &zero, 4);
    assert(!xunlu::parse_native_world_map_view(invalid.data(), invalid.size()));
    const float nan = std::numeric_limits<float>::quiet_NaN();
    std::memcpy(invalid.data() + 0x08, &nan, 4);
    assert(!xunlu::parse_native_world_map_view(invalid.data(), invalid.size()));

    std::ifstream mini_input(argv[3], std::ios::binary);
    const std::vector<std::uint8_t> mini_bytes{
        std::istreambuf_iterator<char>(mini_input), std::istreambuf_iterator<char>()};
    assert(mini_bytes.size() == 0x80);
    const auto mini = xunlu::parse_native_minimap_sample(
        mini_bytes.data(), mini_bytes.size());
    assert(mini && mini->width == 340 && mini->height == 340);
    assert(std::abs(mini->center_x + 10894.622070f) < 0.01f);
    assert(std::abs(mini->center_y - 899.050476f) < 0.01f);
    assert(std::abs(mini->center_z - 439.138855f) < 0.01f);
    assert(!xunlu::parse_native_minimap_sample(mini_bytes.data(), 0x3b));
    auto invalid_mini = mini_bytes;
    std::memcpy(invalid_mini.data() + 0x28, &zero, 4);
    assert(!xunlu::parse_native_minimap_sample(
        invalid_mini.data(), invalid_mini.size()));

    std::ifstream mini_scale_input(argv[4], std::ios::binary);
    const std::vector<std::uint8_t> mini_scale_bytes{
        std::istreambuf_iterator<char>(mini_scale_input),
        std::istreambuf_iterator<char>()};
    assert(mini_scale_bytes.size() == 0x280);
    const auto scaled = xunlu::parse_native_minimap_scale(
        mini_scale_bytes.data(), mini_scale_bytes.size());
    assert(scaled && std::abs(scaled->view.width - 266.66998f) < 0.01f);
    assert(std::abs(scaled->view.center_x + 10897.91113f) < 0.01f);
    assert(std::abs(scaled->canvas_pixels_per_world_unit - 3.333375f) < 0.00001f);
    assert(std::abs(scaled->map_heading_radians -
                    37.9096756 * 3.141592653589793 / 180.0) < 0.00001);
    assert(!xunlu::parse_native_minimap_scale(
        mini_scale_bytes.data(), 0x23f));
    auto invalid_scale = mini_scale_bytes;
    std::memcpy(invalid_scale.data() + 0x23c, &zero, 4);
    assert(!xunlu::parse_native_minimap_scale(
        invalid_scale.data(), invalid_scale.size()));
}
