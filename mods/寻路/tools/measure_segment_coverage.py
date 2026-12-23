"""Measure actual closest road segments at saved 2976 player/target positions."""

from pathlib import Path
import hashlib
import json
import math
import struct

MOD = Path(__file__).resolve().parents[1]
SOURCE = MOD / 'build/standalone/roads-2976.bin'
raw = SOURCE.read_bytes()
assert raw[:8] == b'XLROAD1\0'
format_version, build, count, edge_count = struct.unpack_from('<4I', raw, 8)
assert format_version == 1 and build == 2976
points = [struct.unpack_from('<3f', raw, 24 + 12 * i) for i in range(count)]
offset_start = 24 + 12 * count
offsets = struct.unpack_from(f'<{count + 1}I', raw, offset_start)
assert offsets[0] == 0 and offsets[-1] == edge_count
edge_start = offset_start + 4 * (count + 1)
assert edge_start + 8 * edge_count == len(raw)


def closest(point, horizontal_only):
    best = (math.inf, None)
    for start in range(count):
        a = points[start]
        for edge in range(offsets[start], offsets[start + 1]):
            end, _ = struct.unpack_from('<If', raw, edge_start + 8 * edge)
            if end <= start:
                continue
            b = points[end]
            axes = (0, 2) if horizontal_only else (0, 1, 2)
            denominator = sum((b[k] - a[k]) ** 2 for k in axes)
            if denominator <= 0:
                continue
            t = max(0.0, min(1.0, sum(
                (point[k] - a[k]) * (b[k] - a[k]) for k in axes) / denominator))
            projected = tuple(a[k] + t * (b[k] - a[k]) for k in range(3))
            distance = math.sqrt(sum((point[k] - projected[k]) ** 2 for k in axes))
            if distance < best[0]:
                best = (distance, {'start_vertex': start, 'end_vertex': end,
                                   'fraction': t, 'nearest_xyz': projected})
    return best


player = (-10897.2373046875, 900.5023193359375, 435.9770812988281)
target = (-10802.4736328125, 0.0, 730.5757446289062)
start_distance, start = closest(player, False)
goal_distance, goal = closest(target, True)
report = {'road_graph_sha256': hashlib.sha256(raw).hexdigest(),
          'player_sample_xyz': player, 'nearest_player_3d_distance_m': start_distance,
          'nearest_player_segment': start,
          'target_sample_xz': [target[0], target[2]],
          'nearest_target_2d_distance_m': goal_distance,
          'nearest_target_segment': goal,
          'sample_timing': 'player and target snapshots were not contemporaneous',
          'interpretation': 'Distance to this worldmaproad graph only; not proof of walkability or absence of local roads.'}
out = MOD / 'research/standalone-2976/ROAD-SEGMENT-COVERAGE.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'player_3d_m': start_distance, 'target_2d_m': goal_distance}))
