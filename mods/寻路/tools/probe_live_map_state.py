"""Read-only research probe of a 2976 world-map callback snapshot."""

from pathlib import Path
import ctypes
import hashlib
import json
import math
import struct
import sys
from datetime import datetime, timezone

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/tools'))
from probe_running_game import (K, ModuleEntry, Reader, find_game, snapshot)

EXPECTED_GAME = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
EXPECTED_ASI = '152ba49e195e47542a446e6d79623b5771f073b36a78af85378cd33a6f2d6b79'


def find_loaded_xunlu(pid):
    handle = snapshot(0x18, pid)
    entry = ModuleEntry()
    entry.size = ctypes.sizeof(entry)
    found = []
    try:
        active = K.Module32FirstW(handle, ctypes.byref(entry))
        while active:
            if entry.name.lower() == 'xunlu.asi':
                found.append((int(entry.base), entry.path))
            active = K.Module32NextW(handle, ctypes.byref(entry))
    finally:
        K.CloseHandle(handle)
    if len(found) > 1:
        raise ValueError('multiple XunLu modules')
    return found[0] if found else None


def main():
    result = {'read_only': True, 'status': 'unavailable',
              'sampled_at_utc': datetime.now(timezone.utc).isoformat()}
    game = find_game()
    if game is not None:
        pid, game_base, image_size, game_path = game
        result['pid'] = pid
        if hashlib.sha256(Path(game_path).read_bytes()).hexdigest() != EXPECTED_GAME:
            result['reason'] = 'game build changed'
        else:
            loaded = find_loaded_xunlu(pid)
            if loaded is None:
                result['reason'] = 'failed 0.1.2 XunLu ASI is not loaded'
            else:
                asi_base, asi_path = loaded
                result['asi_sha256'] = hashlib.sha256(Path(asi_path).read_bytes()).hexdigest()
                if result['asi_sha256'] != EXPECTED_ASI:
                    result['reason'] = 'unexpected XunLu ASI build'
                else:
                    reader = Reader(pid, game_base, image_size)
                    try:
                        # Original callback wrapper at 0x151d50 publishes RCX
                        # as the first qword of this snapshot. Verify the game
                        # object type before interpreting any native fields.
                        snapshot_at = asi_base + 0x622520
                        value = reader.ptr(snapshot_at)
                        result['callback_this'] = hex(value)
                        result['plausible_user_pointer'] = (
                            0x0000010000000000 <= value < 0x0000800000000000)
                        if result['plausible_user_pointer']:
                            result['snapshot_hex'] = reader.read(snapshot_at, 80).hex()
                            result['callback_this_stable'] = reader.ptr(snapshot_at) == value
                            if result['callback_this_stable']:
                                result['object_rtti'] = reader.rtti(value)
                                world_slot = reader.ptr(game_base + 0x5670068)
                                result['world_callback_slot'] = {
                                    'absolute': hex(world_slot),
                                    'game_rva': hex(world_slot - game_base)
                                    if game_base <= world_slot < game_base + image_size else None,
                                    'xunlu_rva': hex(world_slot - asi_base)
                                    if asi_base <= world_slot < asi_base + 0x1000000 else None}
                                raw = reader.read(value + 0xa70, 112)
                                result['native_map_fields_hex'] = raw.hex()
                                result['native_view_fields_hex'] = reader.read(
                                    value + 0xa50, 0x60).hex()
                                world_render = reader.ptr(value + 0x5a0)
                                result['world_render_object'] = hex(world_render)
                                if 0x0000010000000000 <= world_render < 0x0000800000000000:
                                    try:
                                        result['world_render_map_fields_hex'] = reader.read(
                                            world_render + 0x140, 0x40).hex()
                                        result['world_render_rtti'] = reader.rtti(world_render)
                                    except (OSError, ValueError) as error:
                                        result['world_render_reason'] = str(error)
                                result['native_map_field_floats'] = {
                                    hex(0xa70 + offset): round(number, 6)
                                    if math.isfinite(number) else str(number)
                                    for offset in range(0, 112, 4)
                                    for number in (struct.unpack_from('<f', raw, offset)[0],)
                                }
                                head = b''.join(reader.read(value + offset, 512)
                                                for offset in range(0, 0xa00, 512))
                                head += reader.read(value + 0xa00, 0x100)
                                result['canvas_pair_candidates'] = [
                                    {'offset': hex(offset), 'values': [x, y]}
                                    for offset in range(0, len(head) - 8, 4)
                                    for x, y in (struct.unpack_from('<ff', head, offset),)
                                    if (abs(x - 1920) < 0.01 and abs(y - 1080) < 0.01)
                                    or (abs(x - 2560) < 0.01 and abs(y - 1440) < 0.01)
                                ]
                                center_x, center_z = struct.unpack_from(
                                    '<ff', bytes.fromhex(result['snapshot_hex']), 8)
                                result['snapshot_world_center'] = [
                                    round(center_x, 6), round(center_z, 6)]
                                result['world_center_pair_candidates'] = [
                                    {'offset': hex(offset), 'values': [x, z]}
                                    for offset in range(0, len(head) - 8, 4)
                                    for x, z in (struct.unpack_from('<ff', head, offset),)
                                    if abs(center_x) > 1 and abs(z - center_z) < 0.01
                                    and abs(x - center_x) < 0.01
                                ]
                                minimap_at = asi_base + 0x622580
                                minimap_object = reader.ptr(minimap_at)
                                result['minimap_callback_this'] = hex(minimap_object)
                                if 0x0000010000000000 <= minimap_object < 0x0000800000000000:
                                    result['minimap_object_rtti'] = reader.rtti(minimap_object)
                                    mini_slot = reader.ptr(game_base + 0x5674f18)
                                    result['minimap_callback_slot'] = {
                                        'absolute': hex(mini_slot),
                                        'game_rva': hex(mini_slot - game_base)
                                        if game_base <= mini_slot < game_base + image_size else None,
                                        'xunlu_rva': hex(mini_slot - asi_base)
                                        if asi_base <= mini_slot < asi_base + 0x1000000 else None}
                                    result['minimap_snapshot_hex'] = reader.read(
                                        minimap_at, 0x128).hex()
                                    mini_head = b''.join(
                                        reader.read(minimap_object + offset, 512)
                                        for offset in range(0, 0x1000, 512))
                                    mini_snapshot = bytes.fromhex(result['minimap_snapshot_hex'])
                                    result['minimap_native_matches'] = {}
                                    for label, offset, size in (
                                            ('center_xyz', 8, 12),
                                            ('layout_xywh', 0xe8, 16)):
                                        needle = mini_snapshot[offset:offset + size]
                                        result['minimap_native_matches'][label] = [
                                            hex(at) for at in range(0, len(mini_head) - size + 1, 4)
                                            if mini_head[at:at + size] == needle]
                                    result['minimap_layout_float_matches'] = {
                                        hex(offset): [hex(at) for at in range(
                                            0, len(mini_head) - 4 + 1, 4)
                                            if mini_head[at:at + 4] == mini_snapshot[offset:offset + 4]]
                                        for offset in (0xe8, 0xec, 0xf0, 0xf4)}
                                    result['minimap_native_header_hex'] = mini_head[:0x300].hex()
                                    result['minimap_native_center_fields_hex'] = mini_head[0x300:0x380].hex()
                                    result['minimap_native_callback_fields_hex'] = mini_head[0x400:0x580].hex()
                                result['status'] = 'observed'
                            else:
                                result['reason'] = 'callback object changed during sample'
                        else:
                            result['reason'] = 'no plausible world-map callback object'
                        result['bytes_read'] = reader.bytes_read
                    except (OSError, ValueError) as error:
                        result['reason'] = str(error)
                    finally:
                        reader.close()
    output = MOD / 'research/standalone-2976/MAP-STATE-LIVE.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                      encoding='utf-8')
    print(json.dumps({key: result.get(key) for key in (
        'status', 'pid', 'callback_this', 'object_rtti',
        'world_callback_slot', 'minimap_callback_slot',
        'world_render_object', 'world_render_rtti', 'world_render_reason',
        'native_map_field_floats', 'canvas_pair_candidates',
        'snapshot_world_center', 'world_center_pair_candidates',
        'minimap_callback_this', 'minimap_object_rtti',
        'minimap_native_matches', 'reason')
        if key in result}, ensure_ascii=False))


if __name__ == '__main__':
    main()
