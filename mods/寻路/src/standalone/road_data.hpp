#pragma once

#include "route_core.hpp"

#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <vector>

namespace xunlu {

struct RoadData {
    std::vector<std::array<float, 3>> positions;
    Graph graph;
    std::vector<std::uint32_t> components;
};

template <typename T>
inline bool read_value(std::istream& input, T& value) {
    return static_cast<bool>(input.read(reinterpret_cast<char*>(&value), sizeof(value)));
}

inline bool load_road_data_stream(std::istream& input, RoadData& output) {
    char magic[8];
    std::uint32_t format, game_build, point_count, edge_count;
    if (!input.read(magic, 8) || !read_value(input, format) ||
        !read_value(input, game_build) || !read_value(input, point_count) ||
        !read_value(input, edge_count) ||
        std::memcmp(magic, "XLROAD1", 8) != 0 || format != 1 || game_build != 2976 ||
        point_count == 0 || point_count > 1000000 || edge_count > 5000000)
        return false;

    RoadData result;
    result.positions.resize(point_count);
    for (auto& point : result.positions) {
        for (float& coordinate : point)
            if (!read_value(input, coordinate) || !std::isfinite(coordinate)) return false;
    }
    std::vector<std::uint32_t> offsets(point_count + 1);
    for (auto& offset : offsets)
        if (!read_value(input, offset)) return false;
    if (offsets.front() != 0 || offsets.back() != edge_count) return false;
    result.graph.resize(point_count);
    for (std::uint32_t node = 0; node < point_count; ++node) {
        if (offsets[node] > offsets[node + 1] || offsets[node + 1] > edge_count)
            return false;
        auto& links = result.graph[node];
        links.reserve(offsets[node + 1] - offsets[node]);
        for (std::uint32_t edge = offsets[node]; edge < offsets[node + 1]; ++edge) {
            std::uint32_t neighbor;
            float weight;
            if (!read_value(input, neighbor) || !read_value(input, weight) ||
                neighbor >= point_count || !std::isfinite(weight) || weight < 0)
                return false;
            links.push_back({neighbor, weight});
        }
    }
    if (input.peek() != std::char_traits<char>::eof()) return false;
    result.components.assign(point_count, UINT32_MAX);
    std::uint32_t component = 0;
    for (std::uint32_t origin = 0; origin < point_count; ++origin) {
        if (result.components[origin] != UINT32_MAX) continue;
        std::vector<std::uint32_t> stack{origin};
        result.components[origin] = component;
        while (!stack.empty()) {
            const auto node = stack.back();
            stack.pop_back();
            for (const auto& edge : result.graph[node]) {
                if (result.components[edge.to] == UINT32_MAX) {
                    result.components[edge.to] = component;
                    stack.push_back(static_cast<std::uint32_t>(edge.to));
                }
            }
        }
        ++component;
    }
    output = std::move(result);
    return true;
}

inline bool load_road_data(const std::filesystem::path& path, RoadData& output) {
    std::ifstream input(path, std::ios::binary);
    return input && load_road_data_stream(input, output);
}

inline bool load_road_data_bytes(const unsigned char* bytes, std::size_t size,
                                 RoadData& output) {
    if (!bytes || !size) return false;
    std::istringstream input(
        std::string(reinterpret_cast<const char*>(bytes), size),
        std::ios::in | std::ios::binary);
    return load_road_data_stream(input, output);
}

}  // namespace xunlu
