#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/native_target_event.hpp"

#include <cassert>
#include <cmath>
#include <fstream>
#include <iterator>
#include <limits>
#include <vector>

int main(int argc, char** argv) {
    assert(argc == 3);
    std::ifstream input(argv[1], std::ios::binary);
    const std::vector<std::uint8_t> bytes{
        std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>()};
    assert(bytes.size() == 0x3d);
    const auto sample = xunlu::parse_native_target_event(bytes.data(), bytes.size());
    assert(sample && sample->event_type == 21 && sample->active);
    assert(std::abs(sample->position[0] + 10802.473633f) < 0.01f);
    assert(sample->position[1] == 0);
    assert(std::abs(sample->position[2] - 730.575745f) < 0.01f);
    assert(!xunlu::parse_native_target_event(bytes.data(), bytes.size() - 1));
    auto invalid = bytes;
    const float nan = std::numeric_limits<float>::quiet_NaN();
    std::memcpy(invalid.data() + 0x20, &nan, 4);
    assert(!xunlu::parse_native_target_event(invalid.data(), invalid.size()));
    invalid = bytes;
    invalid[0x3c] = 2;
    assert(!xunlu::parse_native_target_event(invalid.data(), invalid.size()));

    std::ifstream cleared_input(argv[2], std::ios::binary);
    const std::vector<std::uint8_t> cleared_bytes{
        std::istreambuf_iterator<char>(cleared_input), std::istreambuf_iterator<char>()};
    assert(cleared_bytes.size() == 0x3d);
    const auto cleared = xunlu::parse_native_target_event(
        cleared_bytes.data(), cleared_bytes.size());
    assert(cleared && cleared->event_type == 21 && !cleared->active);
    assert(cleared->position[0] == 0 && cleared->position[1] == 0 &&
           cleared->position[2] == 0);
}
