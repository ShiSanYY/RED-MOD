"""Read-only check of the current 2976 controlled actor and world position."""

from pathlib import Path
import hashlib
import json
import math
import struct
import sys


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/tools'))
from probe_running_game import Reader, find_game  # read-only PROCESS_VM_READ helper


def main():
    game = find_game()
    result = {'read_only': True, 'game_process': None, 'status': 'unavailable'}
    if game is not None:
        pid, base, size, path = game
        result['game_process'] = pid
        expected = json.loads((MOD / 'research/standalone-2976/GAME-ROAD-INVENTORY.json').read_text('utf-8'))[
            'game_exe_sha256']
        actual = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        result['game_exe_sha256'] = actual
        if actual != expected:
            result['reason'] = 'game executable changed from validated 2976 baseline'
        else:
            reader = Reader(pid, base, size)
            try:
                def ptr(address):
                    return reader.ptr(address)

                def typed(address, rva):
                    return address >= 0x10000 and ptr(address) == base + rva

                client_root = ptr(base + 0x6d694f8)
                client_manager = ptr(client_root + 8)
                client_user = ptr(client_manager + 0x58)
                if not typed(client_user, 0x55b59f0):
                    raise ValueError('client user type mismatch')
                entity = struct.unpack('<I', reader.read(client_user + 0x60, 4))[0]
                if not entity:
                    raise ValueError('no controlled entity id')

                manager_root = ptr(base + 0x6d69500)
                manager = ptr(manager_root + 8)
                if not typed(manager, 0x5b25988):
                    raise ValueError('server-user manager type mismatch')
                buckets, used = struct.unpack('<II', reader.read(manager + 0x98, 8))
                if not 0 < buckets <= 100000 or not used:
                    raise ValueError('server-user table unavailable')
                table = ptr(manager + 0xa8)
                values = ptr(manager + 0xb0)
                key = entity & 0xfffff
                bucket = table + (key % buckets) * 0x100
                count = struct.unpack('<I', reader.read(bucket, 4))[0]
                if count > 31:
                    raise ValueError('bucket count invalid')
                server_user = 0
                for index in range(count):
                    candidate_key, slot = struct.unpack('<II', reader.read(bucket + 8 + index * 8, 8))
                    if candidate_key != key:
                        continue
                    if slot > 100000:
                        raise ValueError('server-user slot invalid')
                    node = ptr(values + slot * 8)
                    if struct.unpack('<I', reader.read(node + 4, 4))[0] != key or server_user:
                        raise ValueError('server-user identity ambiguous')
                    server_user = ptr(node + 8)
                if not typed(server_user, 0x5b257a8):
                    raise ValueError('server-user type mismatch')
                if struct.unpack('<I', reader.read(server_user + 0x60, 4))[0] != entity:
                    raise ValueError('server-user entity mismatch')
                actor = ptr(server_user + 0xd0)
                if not typed(actor, 0x5b1e2b0):
                    raise ValueError('controlled actor type mismatch')
                component_table = ptr(actor + 0x68)
                transform = ptr(component_table + 0x1a0)
                raw = reader.read(transform + 0x98, 44)
                again = reader.read(transform + 0x98, 44)
                if raw != again:
                    raise ValueError('player transform changed during read')
                local = struct.unpack_from('<fff', raw, 0x1c)
                tiles = struct.unpack_from('<hh', raw, 0x28)
                world = [local[0] + 1000 * tiles[0], local[1],
                         local[2] + 1000 * tiles[1]]
                if not all(math.isfinite(v) and abs(v) < 1000000 for v in world):
                    raise ValueError('world position invalid')
                result.update(status='ok', entity=entity,
                              actor_vtable_rva=hex(ptr(actor) - base),
                              transform_vtable_rva=hex(ptr(transform) - base),
                              local_position=local, tiles=tiles,
                              world_position=world, bytes_read=reader.bytes_read)
                if '--heading' in sys.argv:
                    heading_raw = reader.read(transform + 0xa4, 0x68)
                    result['heading_fields_stable'] = (
                        heading_raw == reader.read(transform + 0xa4, 0x68))
                    result['heading_fields_hex'] = heading_raw.hex()
                    result['bytes_read'] = reader.bytes_read
            except Exception as error:
                result.update(status='unavailable', reason=str(error), bytes_read=reader.bytes_read)
            finally:
                reader.close()
    name = 'PLAYER-HEADING-LIVE.json' if '--heading' in sys.argv else 'PLAYER-SAMPLE.json'
    output = MOD / 'research/standalone-2976' / name
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
