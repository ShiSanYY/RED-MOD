#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/route_core.hpp"

#include <cassert>
#include <limits>
#include <vector>

int main() {
    using xunlu::Graph;
    using xunlu::shortest_path;
    const Graph graph = {
        {{1, 2}, {2, 10}},
        {{2, 2}},
        {{3, 1}},
        {},
        {},
    };
    assert((shortest_path(graph, 0, 3) == std::vector<std::size_t>{0, 1, 2, 3}));
    assert(shortest_path(graph, 3, 0).empty());
    assert(shortest_path(graph, 0, 4).empty());
    assert((shortest_path(graph, 2, 2) == std::vector<std::size_t>{2}));
    assert(shortest_path(graph, 5, 2).empty());

    Graph invalid = {{{1, -1}, {2, std::numeric_limits<double>::quiet_NaN()}}, {}, {}};
    assert(shortest_path(invalid, 0, 1).empty());
    assert(shortest_path(invalid, 0, 2).empty());
}
