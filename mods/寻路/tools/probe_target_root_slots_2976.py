"""Bounded, read-only survey of target-event root pointers on game 2976."""

from pathlib import Path
import hashlib
import json
import struct
import sys

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/tools'))
from probe_running_game import Reader, find_game

EXPECTED = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'


def main():
    game = find_game()
    if game is None:
        print('game not running')
        return
    pid, base, size, path = game
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == EXPECTED
    reader = Reader(pid, base, size)
    result = {'pid': pid, 'read_only': True, 'slots': []}
    try:
        root = reader.ptr(base + 0x6d691e8)
        result['root'] = hex(root)
        try:
            result['root_rtti'] = reader.rtti(root)
        except (OSError, ValueError) as error:
            result['root_rtti_error'] = str(error)
        raw = reader.read(root, 0x200)
        for offset in range(0, len(raw) - 7, 8):
            address = struct.unpack_from('<Q', raw, offset)[0]
            if not 0x0000010000000000 <= address < 0x0000800000000000:
                continue
            slot = {'offset': hex(offset), 'address': hex(address)}
            try:
                event = reader.read(address, 0x3d)
                slot['event_type'] = event[8]
                slot['active_byte'] = event[0x3c]
                slot['position'] = struct.unpack_from('<fff', event, 0x20)
                if event[8] == 21:
                    slot['event_hex'] = event.hex()
                try:
                    slot['rtti'] = reader.rtti(address)
                except (OSError, ValueError):
                    pass
            except (OSError, ValueError):
                slot['unreadable'] = True
            result['slots'].append(slot)
        result['root_stable'] = reader.ptr(base + 0x6d691e8) == root
        result['bytes_read'] = reader.bytes_read
    finally:
        reader.close()
    out = MOD / 'research/standalone-2976/TARGET-ROOT-SLOTS-LIVE.json'
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
