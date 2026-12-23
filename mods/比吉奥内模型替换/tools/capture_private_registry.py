"""Read a bounded sample of the live prefab registry; never writes game memory."""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / '无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader, find_game


def main():
    game = find_game()
    assert game, 'Game is not running'
    assert hashlib.sha256(Path(game[3]).read_bytes()).hexdigest() == 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
    reader = Reader(*game[:3])
    result = {'pid': game[0], 'read_only': True, 'entries': []}
    try:
        root = reader.ptr(game[1] + 0x6b53058)
        count = struct.unpack('<I', reader.read(root + 0x54, 4))[0]
        array = reader.ptr(root + 0x68)
        assert 0 < count <= 20000
        result.update(root=hex(root), count=count, array=hex(array))
        # Modded entries were appended after the original 15,560 records.
        for i in range(max(0, count - 80), count):
            entry = reader.ptr(array + 8 * i)
            key = reader.ptr(entry + 8)
            data = reader.read(key + 0x18, 96)
            name = data.split(b'\0', 1)[0].decode('ascii', errors='replace')
            result['entries'].append({'index': i, 'key': hex(key), 'name': name})
        result['private_count_tail'] = sum(e['name'].startswith('bjan_') for e in result['entries'])
        result['read_bytes'] = reader.bytes_read
    finally:
        reader.close()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
