"""Validate a candidate 3D point table in the copied fielddefault.road."""

from collections import Counter
from pathlib import Path
import math
import struct


SAMPLE = Path(__file__).resolve().parents[1] / 'research/standalone-2976/samples/fielddefault.road'
COUNT_OFFSET = 1246067


def load_geometry(data):
    count = struct.unpack_from('<I', data, COUNT_OFFSET)[0]
    assert count == 43656
    position = COUNT_OFFSET + 4
    link_counts = Counter()
    kinds = Counter()
    first = []
    points = []
    minima = [math.inf] * 3
    maxima = [-math.inf] * 3
    for expected in range(count):
        if position + 28 > len(data):
            raise ValueError(f'truncated point {expected} at {position}')
        point_id, x, y, z, width, kind, link_count = struct.unpack_from(
            '<IffffII', data, position)
        position += 28
        if point_id != expected or not all(math.isfinite(v) for v in (x, y, z, width)):
            raise ValueError(f'invalid point {expected} at {position}: id={point_id}')
        if link_count > 4096 or position + link_count * 4 > len(data):
            raise ValueError(f'invalid links at point {expected}: {link_count}')
        links = struct.unpack_from(f'<{link_count}I', data, position)
        position += link_count * 4
        link_counts[link_count] += 1
        kinds[kind] += 1
        for axis, value in enumerate((x, y, z)):
            minima[axis] = min(minima[axis], value)
            maxima[axis] = max(maxima[axis], value)
        if expected < 3:
            first.append((point_id, (x, y, z), width, kind, links))
        points.append((x, y, z))
    return points, position, link_counts, kinds, first, minima, maxima


def main():
    data = SAMPLE.read_bytes()
    points, position, link_counts, kinds, first, minima, maxima = load_geometry(data)
    count = len(points)
    print('points', count, 'end', position, 'remaining', len(data) - position)
    print('bounds', tuple(minima), tuple(maxima))
    print('link_counts', link_counts.most_common(12), 'kinds', kinds.most_common(12))
    print('first', first, 'next', data[position:position + 48].hex(' '))


if __name__ == '__main__':
    main()
