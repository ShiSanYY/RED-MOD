"""Read-only comparison of current event and nearby UI-context target fields."""

from pathlib import Path
import hashlib
import json
import math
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
    result = {'pid': pid, 'read_only': True}
    try:
        root = reader.ptr(base + 0x6d691e8)
        context = reader.ptr(root + 0xa0)
        record = reader.ptr(root + 0xa8)
        if record != context + 0x40 or reader.rtti(context)['vtable_rva'] != '0x5590a58':
            raise ValueError('UI context identity or event location changed')
        raw = b''.join(reader.read(context + offset, 512)
                       for offset in range(0, 0x2000, 512))
        target = struct.unpack_from('<fff', raw, 0x60)
        result.update(context=hex(context), event_type=raw[0x48],
                      active=raw[0x7c], event_target_xyz=target)
        matches = []
        for offset in range(0, len(raw) - 8, 4):
            x = struct.unpack_from('<f', raw, offset)[0]
            z = struct.unpack_from('<f', raw, offset + 8)[0]
            if math.isfinite(x) and math.isfinite(z) and abs(x - target[0]) < 0.1 and abs(z - target[2]) < 0.1:
                matches.append({'offset': hex(offset), 'xyz': struct.unpack_from('<fff', raw, offset)})
        result['matching_xyz_offsets'] = matches
        result['context_first_512_hex'] = raw[:512].hex()
        result['stable'] = reader.ptr(root + 0xa0) == context and reader.ptr(root + 0xa8) == record
        result['bytes_read'] = reader.bytes_read
    finally:
        reader.close()
    out = MOD / 'research/standalone-2976/TARGET-CONTEXT-LIVE.json'
    out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in result.items() if key != 'context_first_512_hex'}))


if __name__ == '__main__':
    main()
