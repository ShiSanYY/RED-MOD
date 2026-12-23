#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/road_data.hpp"

#include <cassert>
#include <cmath>

int main(int argc, char** argv) {
    assert(argc == 3);
    xunlu::RoadData data;
    assert(xunlu::load_road_data(argv[1], data));
    xunlu::RoadData rejected;
    assert(!xunlu::load_road_data(argv[2], rejected));
    assert(data.positions.size() == 43656);
    assert(data.graph.size() == 43656);
    const auto route = xunlu::shortest_path(data.graph, 42538, 727);
    assert(route.size() == 1500);
    assert(route.front() == 42538 && route.back() == 727);
    double length = 0;
    for (std::size_t index = 1; index < route.size(); ++index) {
        const auto& links = data.graph[route[index - 1]];
        bool found = false;
        for (const auto& edge : links) {
            if (edge.to == route[index]) {
                length += edge.length;
                found = true;
                break;
            }
        }
        assert(found);
    }
    assert(std::abs(length - 14921.988930883379) < 1);
    assert(xunlu::shortest_path(data.graph, data.graph.size(), 727).empty());
}
