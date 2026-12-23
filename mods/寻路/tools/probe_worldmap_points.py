"""Locate candidate point headers in a copied native road sample; no runtime use."""

from collections import Counter
from pathlib import Path
import math
import struct


SAMPLE = Path(__file__).resolve().parents[1] / 'research/standalone-2976/samples/fielddefault.road'
START = 300569
COUNT = 19362


def plausible(data, offset, expected):
    if offset + 24 > len(data):
        return False
    point_id, x, z, kind, group, unknown = struct.unpack_from('<IffIII', data, offset)
    return (point_id == expected and math.isfinite(x) and math.isfinite(z)
            and -100000 <= x <= 100000 and -100000 <= z <= 100000
            and kind <= 256 and group < 100000 and unknown <= 16)


def main():
    data = SAMPLE.read_bytes()
    offset = START
    lengths = Counter()
    kinds = Counter()
    first_values = Counter()
    second_min = float('inf')
    second_max = float('-inf')
    ambiguous = []
    for point_id in range(COUNT - 1):
        if not plausible(data, offset, point_id):
            raise ValueError(f'bad current point {point_id} at {offset}')
        kind = struct.unpack_from('<I', data, offset + 12)[0]
        kinds[kind] += 1
        value_a, value_b = struct.unpack_from('<ff', data, offset + 4)
        first_values[round(value_a, 4)] += 1
        second_min = min(second_min, value_b)
        second_max = max(second_max, value_b)
        marker = struct.pack('<I', point_id + 1)
        candidates = []
        cursor = offset + 32
        while cursor < offset + 512:
            found = data.find(marker, cursor, offset + 512)
            if found < 0:
                break
            if plausible(data, found, point_id + 1):
                candidates.append(found)
            cursor = found + 1
        if len(candidates) != 1:
            ambiguous.append((point_id, offset, candidates[:10]))
            if len(candidates) >= 2:
                offset = candidates[0]
            else:
                break
        else:
            next_offset = candidates[0]
            lengths[next_offset - offset] += 1
            offset = next_offset
    print('last_point', point_id, 'last_offset', offset, 'kinds', kinds.most_common(10))
    print('lengths', lengths.most_common(20), 'ambiguous', ambiguous[:10],
          'total_ambiguous', len(ambiguous))
    print('first_values', first_values.most_common(12),
          'second_range', second_min, second_max)


if __name__ == '__main__':
    main()
