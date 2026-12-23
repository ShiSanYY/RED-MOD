"""Measure coverage of the independent world-map road graph for saved live inputs."""

from pathlib import Path
import hashlib
import json
import math
import re
import struct

MOD = Path(__file__).resolve().parents[1]
RESEARCH = MOD / 'research/standalone-2976'
GRAPH = MOD / 'build/standalone/roads-2976.bin'
LOG = Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\XunLu-20260923-133044Z.log')
EXPECTED = '16de1f0d0051f18fee381e7196ae44a9c63dd47281faf65a05ebdec2a0e048f5'
TARGET_PATTERN = re.compile(
    r'\[(?P<time>[^]]+)\].*?\[TargetUpdate\] type=map_destination; '
    r'position=\((?P<x>-?[0-9.]+), (?P<y>-?[0-9.]+), (?P<z>-?[0-9.]+)\)')


def nearest(points, coordinate, horizontal_only):
    x, y, z = coordinate
    distances = []
    for index, (px, py, pz) in enumerate(points):
        distance = math.hypot(px - x, pz - z)
        if not horizontal_only:
            distance = math.hypot(distance, py - y)
        distances.append((distance, index))
    distances.sort()
    return [{'vertex': index, 'metres': round(distance, 3),
             'position': [round(value, 3) for value in points[index]]}
            for distance, index in distances[:8]]


def main():
    binary = GRAPH.read_bytes()
    if hashlib.sha256(binary).hexdigest() != EXPECTED or binary[:8] != b'XLROAD1\0':
        raise ValueError('road graph differs from validated 2976 build')
    count = struct.unpack_from('<I', binary, 16)[0]
    points = [struct.unpack_from('<fff', binary, 24 + 12 * index)
              for index in range(count)]
    player = json.loads((RESEARCH / 'PLAYER-SAMPLE.json').read_text('utf-8'))
    if player['status'] != 'ok' or player['game_exe_sha256'] != (
            '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'):
        raise ValueError('player sample is not the validated game build')
    targets = list(TARGET_PATTERN.finditer(LOG.read_text('utf-8', errors='replace')))
    if not targets:
        raise ValueError('no saved map destination event')
    last = targets[-1]
    destination = [float(last[name]) for name in ('x', 'y', 'z')]
    local_sectors = []
    for name in ('roadlevel_-112_0004_-109_0007.roadsector',
                 'roadlevel_-108_0004_-105_0007.roadsector'):
        sample = (RESEARCH / 'samples' / name).read_bytes()
        local_sectors.append({
            'name': name,
            'sha256': hashlib.sha256(sample).hexdigest(),
            'sidewalk_markers': sample.count(struct.pack('<I', 8) + b'sidewalk'),
            'horsesidewalk_markers': sample.count(
                struct.pack('<I', 13) + b'horsesidewalk'),
        })
    report = {
        'graph_sha256': EXPECTED,
        'game_exe_sha256': player['game_exe_sha256'],
        'player_sample_pid': player['game_process'],
        'player_position': player['world_position'],
        'player_nearest_3d': nearest(points, player['world_position'], False),
        'target_event_time': last['time'],
        'target_position': destination,
        'target_height_is_unknown': destination[1] == 0,
        'samples_noncontemporaneous': True,
        'target_nearest_xz': nearest(points, destination, True),
        'local_sectors': local_sectors,
        'limitation': 'Graph coverage only; no claim that a straight connector is walkable.',
    }
    output = RESEARCH / 'ROAD-COVERAGE-LIVE.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                      encoding='utf-8')
    print(json.dumps({'player_metres': report['player_nearest_3d'][0]['metres'],
                      'target_metres': report['target_nearest_xz'][0]['metres'],
                      'local_sectors': local_sectors}, ensure_ascii=False))


if __name__ == '__main__':
    main()
