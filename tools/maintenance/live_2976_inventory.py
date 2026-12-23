"""Read-only process inventory and firearm world-pointer candidate check."""

from pathlib import Path
import hashlib
import json
import struct
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/maintenance'))
import live_conflict_audit as live


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    game = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
    expected = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
    assert sha(game.read_bytes()) == expected
    pid = live.process_id()
    modules = live.modules(pid)
    host = next(m for m in modules if m['name'].lower() == 'crimsondesert.exe')
    asi = [m for m in modules if m['name'].lower().endswith('.asi')]
    handle = live.K.OpenProcess(0x410, False, pid)
    if not handle:
        raise RuntimeError('Read-only OpenProcess failed')

    def pointer(address):
        return struct.unpack('<Q', live.read(handle, address, 8))[0]

    candidates = []
    try:
        for offset in range(-0x200, 0x208, 8):
            rva = 0x6d691b0 + offset
            try:
                world = pointer(host['base'] + rva)
                manager = pointer(world + 0x30)
                user = pointer(manager + 0x58)
                actor = pointer(user + 0xd8)
                components = pointer(actor + 0x68)
                controller = pointer(components + 64)
                control = pointer(controller + 0xe8)
                holder = pointer(control + 0x88)
                slot = pointer(holder + 0x88)
                if min(world, manager, user, actor, components, controller, control, holder, slot) < 0x10000:
                    continue
            except (OSError, ValueError):
                continue
            candidates.append({'rva': hex(rva), 'offset_from_2949': offset,
                               'chain_readable': True, 'slot_readable': True})
    finally:
        live.K.CloseHandle(handle)
    result = {'pid': pid, 'game_sha256': expected,
              'loaded_asi': [{'name': m['name'], 'path': m['path']} for m in asi],
              'firearm_world_candidates': candidates,
              'scope': 'ReadProcessMemory only; readable chain is not semantic proof',
              'process_written': False}
    out = ROOT / 'research/update-2976/LIVE-INVENTORY.json'
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'pid': pid, 'loaded_asi': [m['name'] for m in asi],
                      'firearm_world_candidates': candidates}, ensure_ascii=False))


if __name__ == '__main__':
    main()
