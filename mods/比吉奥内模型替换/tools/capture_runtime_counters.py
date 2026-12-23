"""Read exported 0.4.0 ASI counters from the existing game process."""
import ctypes
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / '无限生存与风雨项链零冷却/tools'))
from memory_readonly import K, ModuleEntry, Reader, find_game, snapshot


def main():
    game = find_game()
    assert game, 'Game is not running'
    assert hashlib.sha256(Path(game[3]).read_bytes()).hexdigest() == 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
    snap = snapshot(0x18, game[0])
    entry = ModuleEntry()
    entry.size = ctypes.sizeof(entry)
    base = None
    try:
        ok = K.Module32FirstW(snap, ctypes.byref(entry))
        while ok:
            if entry.name.lower() == 'bijiaoneitihuan.asi':
                base = int(entry.base)
                break
            ok = K.Module32NextW(snap, ctypes.byref(entry))
    finally:
        K.CloseHandle(snap)
    assert base, 'ASI is not loaded'
    expected = hashlib.sha256((ROOT / 'build/kliff-runtime-0.4.0/BiJiAoNeiTiHuan.asi').read_bytes()).hexdigest()
    assert hashlib.sha256(Path(entry.path).read_bytes()).hexdigest() == expected
    reader = Reader(*game[:3])
    try:
        # Exported getter functions are verified before following their RIP-relative load.
        fields = {}
        for label, rva in [('status', 0x1ea90), ('swaps', 0x1eaa0), ('unlinks', 0x1eab0)]:
            code = reader.read(base + rva, 11)
            assert code[:6] == b'\x55\x48\x89\xe5\x8b\x05'
            disp = struct.unpack_from('<i', code, 6)[0]
            address = base + rva + 10 + disp
            fields[label] = {'address': hex(address), 'value': struct.unpack('<I', reader.read(address, 4))[0]}
        # The two increment sites below were located in this exact, hash-checked
        # 0.4.0 image. They are diagnostic counters, not game state.
        for label, increment_rva in [('rejects', 0x1f695), ('misses', 0x1f6d7)]:
            code = reader.read(base + increment_rva, 7)
            assert code[:3] == b'\xf0\xff\x05'
            disp = struct.unpack_from('<i', code, 3)[0]
            address = base + increment_rva + 7 + disp
            fields[label] = {'address': hex(address), 'value': struct.unpack('<I', reader.read(address, 4))[0]}
        result = {'pid': game[0], 'asi_base': hex(base), 'read_only': True, 'counters': fields}
    finally:
        reader.close()
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
