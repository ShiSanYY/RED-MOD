"""Check candidate world-map road segments against native 3D point geometry."""

from collections import Counter
from pathlib import Path
import hashlib
import heapq
import json
import math
import struct

from probe_worldmap_geometry import load_geometry
from probe_worldmap_points import COUNT, START, plausible


MOD = Path(__file__).resolve().parents[1]
SAMPLE = MOD / 'research/standalone-2976/samples/fielddefault.road'


def main():
    data = SAMPLE.read_bytes()
    manifest = json.loads((MOD / 'research/standalone-2976/SAMPLES.json').read_text('utf-8'))
    source_record = next(row for row in manifest['records'] if row['copy'] == SAMPLE.name)
    source_hash = hashlib.sha256(data).hexdigest()
    if source_hash != source_record['sha256']:
        raise ValueError('copied game-road sample hash mismatch')
    points, geometry_end, _, _, _, minima, maxima = load_geometry(data)
    starts = [START]
    for point_id in range(COUNT - 1):
        current = starts[-1]
        marker = struct.pack('<I', point_id + 1)
        candidates = []
        cursor = current + 32
        while cursor < current + 512:
            found = data.find(marker, cursor, current + 512)
            if found < 0:
                break
            if plausible(data, found, point_id + 1):
                candidates.append(found)
            cursor = found + 1
        if len(candidates) != 1:
            raise ValueError(f'segment {point_id + 1}: {len(candidates)} header candidates')
        starts.append(candidates[0])

    starts.append(1246067)  # validated 43,656-point table count in this hashed sample
    gaps = Counter()
    lengths = []
    failures = []
    first = []
    adjacency = [[] for _ in points]
    extra_kinds = Counter()
    for segment_id in range(COUNT):
        start, next_start = starts[segment_id:segment_id + 2]
        ident, width, recorded_length, kind, group, unknown = struct.unpack_from(
            '<IffIII', data, start)
        ref_a, ref_b, middle_count = struct.unpack_from('<III', data, start + 26)
        if middle_count > 4096:
            raise ValueError(f'segment {segment_id}: bad point count {middle_count}')
        middle = struct.unpack_from(f'<{middle_count}I', data, start + 38)
        common_end = start + 43 + middle_count * 4
        if ident != segment_id or common_end > next_start:
            raise ValueError(f'segment {segment_id}: bad size or id')
        gap = next_start - common_end
        gaps[gap] += 1
        if gap:
            extra_kinds[kind] += 1
        ids = (ref_a, *middle, ref_b)
        if any(node >= len(points) for node in ids):
            failures.append({'segment': segment_id, 'reason': 'point ID outside geometry'})
            continue
        geometric_length = sum(math.dist(points[a], points[b])
                               for a, b in zip(ids, ids[1:]))
        for a, b in zip(ids, ids[1:]):
            weight = math.dist(points[a], points[b])
            adjacency[a].append((b, weight))
            adjacency[b].append((a, weight))
        if not math.isfinite(recorded_length) or recorded_length < 0:
            failures.append({'segment': segment_id, 'reason': 'invalid length'})
            continue
        lengths.append((recorded_length, geometric_length))
        if segment_id < 3:
            first.append({'id': segment_id, 'width': width,
                          'recorded_length': recorded_length,
                          'geometric_length': geometric_length,
                          'point_ids': ids, 'kind': kind, 'group': group,
                          'unknown': unknown})
    differences = [abs(a - b) for a, b in lengths]
    visited = [False] * len(points)
    components = []
    largest = []
    for origin in range(len(points)):
        if visited[origin]:
            continue
        stack = [origin]
        visited[origin] = True
        members = []
        while stack:
            node = stack.pop()
            members.append(node)
            for neighbor, _ in adjacency[node]:
                if not visited[neighbor]:
                    visited[neighbor] = True
                    stack.append(neighbor)
        components.append(len(members))
        if len(members) > len(largest):
            largest = members
    start = min(largest, key=lambda node: points[node][0])
    goal = max(largest, key=lambda node: points[node][0])
    distance = {start: 0.0}
    previous = {}
    queue = [(0.0, start)]
    while queue:
        cost, node = heapq.heappop(queue)
        if cost != distance[node]:
            continue
        if node == goal:
            break
        for neighbor, weight in adjacency[node]:
            next_cost = cost + weight
            if next_cost < distance.get(neighbor, math.inf):
                distance[neighbor] = next_cost
                previous[neighbor] = node
                heapq.heappush(queue, (next_cost, neighbor))
    route = []
    if goal in distance:
        node = goal
        while node != start:
            route.append(node)
            node = previous[node]
        route.append(start)
        route.reverse()
    if failures or len(lengths) != COUNT or max(differences) > 1.0:
        raise ValueError('road network validation failed; refusing binary graph output')
    build = MOD / 'build/standalone'
    build.mkdir(parents=True, exist_ok=True)
    graph_file = build / 'roads-2976.bin'
    with graph_file.open('wb') as output:
        output.write(struct.pack('<8sIIII', b'XLROAD1', 1, 2976,
                                 len(points), sum(map(len, adjacency))))
        for x, y, z in points:
            output.write(struct.pack('<fff', x, y, z))
        offset = 0
        output.write(struct.pack('<I', offset))
        for links in adjacency:
            offset += len(links)
            output.write(struct.pack('<I', offset))
        for links in adjacency:
            for neighbor, weight in links:
                output.write(struct.pack('<If', neighbor, weight))
    graph_hash = hashlib.sha256(graph_file.read_bytes()).hexdigest()
    report = {
        'sample': SAMPLE.name,
        'source_sha256': source_hash,
        'validation_scope': 'offline native sample; geometry and segment references only',
        'segments': len(starts) - 1,
        'geometry_points': len(points),
        'geometry_bounds_min': minima,
        'geometry_bounds_max': maxima,
        'geometry_end': geometry_end,
        'segment_extra_bytes': dict(sorted(gaps.items())),
        'extra_record_kinds': dict(sorted(extra_kinds.items())),
        'valid_reference_segments': len(lengths),
        'failures_first_20': failures[:20],
        'max_length_difference': max(differences) if differences else None,
        'matching_within_0_1m': sum(delta <= 0.1 for delta in differences),
        'graph_components': len(components),
        'largest_component_points': max(components),
        'component_sizes_top_10': sorted(components, reverse=True)[:10],
        'sample_route': {'start_vertex': start, 'goal_vertex': goal,
                         'distance_metres': distance.get(goal),
                         'vertex_count': len(route),
                         'first_vertices': route[:8], 'last_vertices': route[-8:]},
        'compact_graph': {'path': str(graph_file.relative_to(MOD)),
                          'size': graph_file.stat().st_size,
                          'sha256': graph_hash},
        'first_segments': first,
    }
    output = MOD / 'research/standalone-2976/WORLDMAP-NETWORK-VALIDATION.json'
    output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in
                      ('segments', 'geometry_points', 'valid_reference_segments',
                       'max_length_difference', 'matching_within_0_1m',
                       'segment_extra_bytes', 'extra_record_kinds',
                       'graph_components', 'largest_component_points',
                       'sample_route', 'failures_first_20')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
