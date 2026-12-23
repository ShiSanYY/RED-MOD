"""Read-only scan of the meditation day-clock registry around its old global."""
from pathlib import Path
import hashlib
import json
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/maintenance'))
import live_conflict_audit as live

GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
EXPECTED = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'


def main():
    assert hashlib.sha256(GAME.read_bytes()).hexdigest() == EXPECTED
    pid = live.process_id()
    base = next(m['base'] for m in live.modules(pid) if m['name'].lower() == 'crimsondesert.exe')
    handle = live.K.OpenProcess(0x410, False, pid)
    if not handle:
        raise RuntimeError('read-only OpenProcess failed')

    def read(address, n):
        if address < 0x10000 or n > 32:
            raise ValueError('invalid read')
        return live.read(handle, address, n)

    def ptr(address):
        return struct.unpack('<Q', read(address, 8))[0]

    candidates = []
    region_key = None
    try:
        world = ptr(base + 0x6d69190)
        holder = ptr(world + 0xc8)
        region = ptr(holder)
        region_key = struct.unpack('<H', read(region + 0x2b2, 2))[0]
        for rva in range(0x6d6e210, 0x6d6e610, 8):
            try:
                registry = ptr(base + rva)
                count = struct.unpack('<I', read(registry + 8, 4))[0]
                if not 1 <= count <= 65536:
                    continue
                array = ptr(registry + 0x58)
                first = ptr(array)
                selected = ptr(array + region_key * 8) if region_key < count else 0
                if first < 0x10000 or (selected and selected < 0x10000):
                    continue
                override = read(selected + 0x69, 1)[0] if selected else None
                key32 = struct.unpack('<I', read(selected, 4))[0] if selected else None
                candidates.append({'rva': hex(rva), 'count': count,
                                   'selected_row_readable': bool(selected),
                                   'selected_key32': key32, 'selected_override': override})
            except (OSError, ValueError, struct.error):
                continue
    finally:
        live.K.CloseHandle(handle)
    report = {'pid': pid, 'game_sha256': EXPECTED, 'access': 'PROCESS_VM_READ only',
              'region_key': region_key, 'candidates': candidates,
              'scope': 'table shape only; native registry identity requires independent evidence',
              'process_written': False}
    out = ROOT / 'mods/冥想功能/research/update-2976'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'CALENDAR-REGISTRY-LEADS.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
