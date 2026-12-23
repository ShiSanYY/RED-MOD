"""Replay an accepted 2949 minimap point against independent 2976 road data."""

from pathlib import Path
import hashlib
import json
import math
import re
import struct

MOD = Path(__file__).resolve().parents[1]
LOG = MOD / 'research/release-0.1.1/XunLu-20260922-100321Z.log'
GRAPH = MOD / 'build/standalone/roads-2976.bin'
line = next(row for row in LOG.read_text('utf-8', errors='replace').splitlines()
            if row.startswith('[2026-09-22T10:08:37.647Z] [MinimapProjection]'))


def value(pattern):
    match = re.search(pattern, line)
    assert match, pattern
    return tuple(float(part) for part in match.groups())


screen_x, screen_y = value(r'first=\(([-\d.]+),([-\d.]+)\)')
center_x, center_y = value(r'center=\(([-\d.]+),([-\d.]+)\)')
player_x, _, player_z = value(r'snapshot_player=\(([-\d.]+),([-\d.]+),([-\d.]+)\)')
(pixels_per_world_unit,) = value(r'composed_pixels_per_world_unit=([-\d.]+)')
(heading,) = value(r'map_heading=([-\d.]+)')
(reported_distance,) = value(r'route_start_world_distance=([-\d.]+)')

raw = GRAPH.read_bytes()
assert raw[:8] == b'XLROAD1\0'
format_version, build, count, _ = struct.unpack_from('<4I', raw, 8)
assert format_version == 1 and build == 2976 and count == 43656
points = (struct.unpack_from('<3f', raw, 24 + 12 * index)
          for index in range(count))
nearest_distance, nearest_index, nearest = min(
    (math.hypot(x - player_x, z - player_z), index, (x, y, z))
    for index, (x, y, z) in enumerate(points))
east = (nearest[0] - player_x) * pixels_per_world_unit
south = -(nearest[2] - player_z) * pixels_per_world_unit
predicted_x = center_x + math.cos(heading) * east + math.sin(heading) * south
predicted_y = center_y - math.sin(heading) * east + math.cos(heading) * south
error = math.hypot(predicted_x - screen_x, predicted_y - screen_y)
assert nearest_index == 41626
assert abs(nearest_distance - reported_distance) < 0.001
assert error < 0.01
report = {
    'source_log_sha256': hashlib.sha256(LOG.read_bytes()).hexdigest(),
    'road_graph_sha256': hashlib.sha256(raw).hexdigest(),
    'game_build_of_graph': build,
    'successful_prior_build_log': 2949,
    'route_start_vertex': nearest_index,
    'route_start_world_xz': [nearest[0], nearest[2]],
    'reported_world_distance_m': reported_distance,
    'independent_world_distance_m': nearest_distance,
    'reported_first_screen_point': [screen_x, screen_y],
    'independent_first_screen_point': [predicted_x, predicted_y],
    'screen_error_px': error,
    'limitation': 'Projection math is replayed from prior accepted rendering; current 2976 heading source and GPU overlay are still unverified.'
}
out = MOD / 'research/standalone-2976/MINIMAP-PROJECTION-REPLAY.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'nearest_index': nearest_index, 'world_distance_m': nearest_distance,
                  'screen_error_px': error}))
