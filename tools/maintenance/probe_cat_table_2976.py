"""Find the cat charm definition global in the live 2976 process, read-only."""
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
    host = next(m for m in live.modules(pid) if m['name'].lower() == 'crimsondesert.exe')
    handle = live.K.OpenProcess(0x410, False, pid)
    if not handle:
        raise RuntimeError('read-only OpenProcess failed')

    def data(address, size):
        if address < 0x10000 or size > 64:
            raise ValueError('bad address or size')
        return live.read(handle, address, size)

    def ptr(address):
        return struct.unpack('<Q', data(address, 8))[0]

    found = []
    try:
        for rva in range(0x6d69900, 0x6d69b20, 8):
            try:
                table = ptr(host['base'] + rva)
                count = struct.unpack('<I', data(table + 8, 4))[0]
                if not 6221 < count < 20000:
                    continue
                rows = ptr(table + 0x58)
                definition = ptr(rows + 6221 * 8)
                string = ptr(definition + 8)
                chars = ptr(string)
                key = data(chars, len(b'Pet_Bond_Amulet\0'))
                destination = struct.unpack('<H', data(definition + 0x428, 2))[0]
                if key == b'Pet_Bond_Amulet\0' and destination == 1:
                    found.append({'rva': hex(rva), 'row_count': count,
                                  'row': 6221, 'key': 'Pet_Bond_Amulet',
                                  'destination': destination})
            except (OSError, ValueError, struct.error):
                continue
    finally:
        live.K.CloseHandle(handle)
    output = {'pid': pid, 'game_sha256': EXPECTED, 'access': 'PROCESS_VM_READ only',
              'matches': found, 'process_written': False,
              'scope': 'single definition identity; native lookup semantics not established'}
    out = ROOT / 'mods/猫猫/research/update-2976'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'CHARM-TABLE.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(output, ensure_ascii=False))


if __name__ == '__main__':
    main()
