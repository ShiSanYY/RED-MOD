#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/native_map_view.hpp"

#include <cassert>
#include <fstream>
#include <iterator>
#include <vector>

static std::vector<std::uint8_t> read(const char* path) {
    std::ifstream input(path, std::ios::binary);
    return {std::istreambuf_iterator<char>(input),
            std::istreambuf_iterator<char>()};
}

int main(int argc, char** argv) {
    assert(argc == 3);
    const auto opened = read(argv[1]);
    const auto closed = read(argv[2]);
    assert(opened.size() == 0xb00 && closed.size() == 0xb00);
    const auto active = xunlu::parse_native_world_map_active(
        opened.data(), opened.size());
    const auto inactive = xunlu::parse_native_world_map_active(
        closed.data(), closed.size());
    assert(active && *active && inactive && !*inactive);
    assert(!xunlu::parse_native_world_map_active(opened.data(), 0xaea));
    auto invalid = opened;
    invalid[0xaea] = 2;
    assert(!xunlu::parse_native_world_map_active(invalid.data(), invalid.size()));
}
