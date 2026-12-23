#ifdef NDEBUG
#undef NDEBUG
#endif

#include "embedded_roads.hpp"
#include "../src/standalone/road_data.hpp"

#include <cassert>

int main() {
    xunlu::RoadData data;
    assert(xunlu::load_road_data_bytes(xunlu::embedded_roads,
                                       sizeof(xunlu::embedded_roads), data));
    assert(data.positions.size() == 43656);
    assert(xunlu::shortest_path(data.graph, 42538, 727).size() == 1500);
    xunlu::RoadData rejected;
    assert(!xunlu::load_road_data_bytes(xunlu::embedded_roads,
                                         sizeof(xunlu::embedded_roads) - 1,
                                         rejected));
}
