"""Test a bounded hypothesis for native .road adjacency records."""

from pathlib import Path
import struct


SAMPLES = Path(__file__).resolve().parents[1] / 'research/standalone-2976/samples'


def inspect(path):
    data = path.read_bytes()
    position = 0

    def u32():
        nonlocal position
        if position + 4 > len(data):
            raise ValueError(f'truncated u32 at {position}')
        value = struct.unpack_from('<I', data, position)[0]
        position += 4
        return value

    def array():
        nonlocal position
        count = u32()
        if count > 4096 or position + count * 4 > len(data):
            raise ValueError(f'invalid array count {count} at {position - 4}')
        values = struct.unpack_from(f'<{count}I', data, position)
        position += count * 4
        return values

    version = u32()
    bounds = struct.unpack_from('<4i', data, position)
    position += 16
    category_count = u32()
    if version != 46 or category_count > 16:
        raise ValueError(f'bad header {version=} {category_count=}')
    print(path.name, 'bounds', bounds, 'categories', category_count)
    for category_index in range(category_count):
        name_length = u32()
        if name_length > 128 or position + name_length > len(data):
            raise ValueError(f'bad name length {name_length} at {position - 4}')
        name = data[position:position + name_length].decode('ascii')
        position += name_length
        node_count = u32()
        if node_count > 1_000_000:
            raise ValueError(f'bad node count {node_count} at {position - 4}')
        first = []
        for i in range(node_count):
            node_id = u32()
            first_links = array()
            second_links = array()
            if position >= len(data):
                raise ValueError(f'missing flag at {position}')
            flag = data[position]
            position += 1
            if i < 2:
                first.append((node_id, first_links[:4], second_links[:4], flag))
        point_count = u32()
        print(category_index, name, 'nodes', node_count, 'points', point_count,
              'first', first, 'end', position)
        if point_count:
            raise ValueError(f'point records not decoded at {position}')
        extra_count = u32()
        if extra_count:
            raise ValueError(f'extra records not decoded at {position}: {extra_count}')
    print('file_end', len(data), 'position', position)
    if position != len(data):
        raise ValueError('trailing data')


if __name__ == '__main__':
    for sample in ('fielddefault.road', 'roadlevel.road', 'navigraph.road'):
        try:
            inspect(SAMPLES / sample)
        except Exception as exc:
            print(sample, type(exc).__name__, str(exc))
