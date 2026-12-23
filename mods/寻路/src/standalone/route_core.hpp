#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <limits>
#include <queue>
#include <utility>
#include <vector>

namespace xunlu {

// Node and edge data must come from a separately validated game-road reader.
struct Edge {
    std::size_t to;
    double length;
};

using Graph = std::vector<std::vector<Edge>>;

// Empty means that the two nodes are not connected.
inline std::vector<std::size_t> shortest_path(const Graph& graph,
                                               std::size_t start,
                                               std::size_t goal) {
    if (start >= graph.size() || goal >= graph.size()) return {};
    const double infinity = std::numeric_limits<double>::infinity();
    std::vector<double> distance(graph.size(), infinity);
    std::vector<std::size_t> previous(graph.size(), graph.size());
    using QueueItem = std::pair<double, std::size_t>;
    std::priority_queue<QueueItem, std::vector<QueueItem>, std::greater<QueueItem>> queue;
    distance[start] = 0;
    queue.emplace(0, start);

    while (!queue.empty()) {
        const auto [cost, node] = queue.top();
        queue.pop();
        if (cost != distance[node]) continue;
        if (node == goal) break;
        for (const Edge& edge : graph[node]) {
            if (edge.to >= graph.size() || !std::isfinite(edge.length) || edge.length < 0)
                continue;
            const double next = cost + edge.length;
            if (next < distance[edge.to]) {
                distance[edge.to] = next;
                previous[edge.to] = node;
                queue.emplace(next, edge.to);
            }
        }
    }

    if (!std::isfinite(distance[goal])) return {};
    std::vector<std::size_t> path;
    for (std::size_t node = goal; node != graph.size(); node = previous[node])
        path.push_back(node);
    std::reverse(path.begin(), path.end());
    return path;
}

}  // namespace xunlu
