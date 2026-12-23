"""Read-only exact-coordinate scan; research only, never used by the ASI."""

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

EXPECTED = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
TARGET_X = -9164.8759765625
TARGET_Z = -4734.0673828125


class MemoryInfo(c.Structure):
    _fields_ = [('base', c.c_void_p), ('allocation_base', c.c_void_p),
                ('allocation_protect', c.c_uint32), ('partition_id', c.c_uint16),
                ('padding', c.c_uint16), ('size', c.c_size_t),
                ('state', c.c_uint32), ('protect', c.c_uint32),
                ('kind', c.c_uint32), ('padding2', c.c_uint32)]


K.VirtualQueryEx.argtypes = [c.c_void_p, c.c_void_p, c.POINTER(MemoryInfo), c.c_size_t]
K.VirtualQueryEx.restype = c.c_size_t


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
    x_bytes = struct.pack('<f', TARGET_X)
    hits = []
    scanned = 0
    regions = 0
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
            regions += 1
            cursor = base
            while cursor < end and scanned < 6 * (1 << 30) and time.monotonic() - start < 90:
                length = min(1 << 20, end - cursor)
                buffer = c.create_string_buffer(length)
                done = c.c_size_t()
                if K.ReadProcessMemory(handle, cursor, buffer, length, c.byref(done)) and done.value == length:
                    data = buffer.raw
                    scanned += length
                    pos = data.find(x_bytes)
                    while pos >= 0:
                        for gap in (4, 8, 12):
                            if pos + gap + 4 <= length and data[pos + gap:pos + gap + 4] == struct.pack('<f', TARGET_Z):
                                hits.append({'address': hex(cursor + pos), 'gap': gap,
                                             'region_base': hex(base), 'region_size': info.size})
                                break
                        if len(hits) >= 100:
                            break
                        pos = data.find(x_bytes, pos + 1)
                cursor += length
            if len(hits) >= 100:
                break
    finally:
        K.CloseHandle(handle)
    report = {'pid': pid, 'read_only': True, 'target_xz': [TARGET_X, TARGET_Z],
              'bytes_scanned': scanned, 'regions_scanned': regions,
              'elapsed_seconds': round(time.monotonic() - start, 3), 'hits': hits,
              'complete_scan': address >= 0x0000800000000000}
    out = MOD / 'research/standalone-2976/TARGET-PERSISTENCE-SCAN.json'
    out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
