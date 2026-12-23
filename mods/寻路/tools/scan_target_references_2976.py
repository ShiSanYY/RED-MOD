"""Read-only pointer-reference scan around a live target-coordinate record."""

from pathlib import Path
import ctypes as c
import hashlib
import json
import struct
import sys
import time

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/tools'))
from probe_running_game import K, find_game
from scan_persistent_target_2976 import MemoryInfo, EXPECTED

HIT = 0x4dfce89c0e0
NEEDLES = {name: struct.pack('<Q', HIT + offset) for name, offset in {
    'minus_0x200': -0x200, 'minus_0x100': -0x100,
    'minus_0x80': -0x80, 'minus_0x40': -0x40,
    'minus_0x10': -0x10, 'coordinates': 0}.items()}


def main():
    game = find_game()
    if game is None:
        print('game not running')
        return
    pid, _, _, path = game
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == EXPECTED
    handle = K.OpenProcess(0x0010 | 0x0400, False, pid)
    if not handle:
        raise c.WinError(c.get_last_error())
    hits = []
    scanned = 0
    start = time.monotonic()
    address = 0x0000010000000000
    try:
        while address < 0x0000800000000000 and scanned < 6 * (1 << 30) and time.monotonic() - start < 90:
            info = MemoryInfo()
            if not K.VirtualQueryEx(handle, address, c.byref(info), c.sizeof(info)):
                break
            base = int(info.base)
            end = base + info.size
            if end <= address:
                break
            address = end
            if info.state != 0x1000 or info.kind != 0x20000 or info.protect & (0x100 | 0x01):
                continue
            if not info.protect & (0x02 | 0x04 | 0x08 | 0x20 | 0x40 | 0x80):
                continue
            cursor = base
            while cursor < end and scanned < 6 * (1 << 30) and time.monotonic() - start < 90:
                length = min(1 << 20, end - cursor)
                buffer = c.create_string_buffer(length)
                done = c.c_size_t()
                if K.ReadProcessMemory(handle, cursor, buffer, length, c.byref(done)) and done.value == length:
                    data = buffer.raw
                    scanned += length
                    for name, needle in NEEDLES.items():
                        pos = data.find(needle)
                        while pos >= 0:
                            hits.append({'address': hex(cursor + pos), 'points_to': name,
                                         'region_base': hex(base)})
                            if len(hits) >= 100:
                                break
                            pos = data.find(needle, pos + 1)
                cursor += length
            if len(hits) >= 100:
                break
    finally:
        K.CloseHandle(handle)
    result = {'pid': pid, 'read_only': True, 'hits': hits,
              'bytes_scanned': scanned,
              'elapsed_seconds': round(time.monotonic() - start, 3)}
    out = MOD / 'research/standalone-2976/TARGET-REFERENCE-SCAN.json'
    out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
