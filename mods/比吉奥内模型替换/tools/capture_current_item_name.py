"""Read current known helmet item descriptor (build 2850, VM_READ only)."""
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
    items = []
    try:
        holder = reader.ptr(game[1] + 0x6c2e2e8)
        array = reader.ptr(holder + 0x58)
        count = struct.unpack('<I', reader.read(holder + 8, 4))[0]
        string_holder = reader.ptr(game[1] + 0x6c2e2c0)
        string_array = reader.ptr(string_holder + 0x58)
        string_count = struct.unpack('<I', reader.read(string_holder + 8, 4))[0]
        assert 5747 < count < 65536
        for item_id in (5592, 5747):
            desc = reader.ptr(array + item_id * 8)
            name_wrapper = reader.ptr(desc + 8)
            data = reader.ptr(name_wrapper)
            length = struct.unpack('<I', reader.read(name_wrapper + 8, 4))[0]
            assert 0 < length < 240
            name = reader.read(data, length).decode('utf-8')
            icon = reader.ptr(desc + 0x90)
            slot = struct.unpack('<H', reader.read(icon, 2))[0]
            assert slot < string_count
            info = reader.ptr(string_array + slot * 8)
            icon_wrapper = reader.ptr(info + 0x18)
            icon_data = reader.ptr(icon_wrapper)
            icon_length = struct.unpack('<I', reader.read(icon_wrapper + 8, 4))[0]
            assert 0 < icon_length < 240
            icon_name = reader.read(icon_data, icon_length).decode('utf-8')
            items.append({'id': item_id, 'name': name, 'icon_name': icon_name})
        result = {'pid': game[0], 'read_only': True, 'items': items}
    finally:
        reader.close()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
