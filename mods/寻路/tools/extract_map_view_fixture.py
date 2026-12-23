"""Preserve the verified visible-map byte sample for standalone native tests."""

from pathlib import Path
import hashlib
import json
import struct

MOD = Path(__file__).resolve().parents[1]
EVIDENCE = MOD / 'research/standalone-2976/MAP-STATE-VISIBLE.json'
OUTPUT = MOD / 'build/standalone/map-view-2976.bin'
SECOND_EVIDENCE = MOD / 'research/standalone-2976/MAP-STATE-RENDER-NULL-VISIBLE.json'
SECOND_OUTPUT = MOD / 'build/standalone/map-view-2976-second.bin'
MINI_EVIDENCE = MOD / 'research/standalone-2976/MAP-STATE-MINIMAP-VISIBLE.json'
MINI_OUTPUT = MOD / 'build/standalone/minimap-view-2976.bin'
MINI_SCALE_EVIDENCE = MOD / 'research/standalone-2976/MINIMAP-STATE-PPU-2976.json'
MINI_SCALE_OUTPUT = MOD / 'build/standalone/minimap-scale-2976.bin'

record = json.loads(EVIDENCE.read_text('utf-8'))
assert record['status'] == 'observed'
assert record['object_rtti']['type'] == '.?AVUIGamePlayControlRootWorldMap@uiCommonScript@pa@@'
assert record['object_rtti']['vtable_rva'] == '0x566ff50'
raw = bytes.fromhex(record['native_view_fields_hex'])
assert len(raw) == 0x60
assert all(abs(actual - saved) < 0.001 for actual, saved in zip(
    struct.unpack_from('<ff', raw, 0x08), record['snapshot_world_center']))
assert struct.unpack_from('<ff', raw, 0x18) == (1920.0, 1080.0)
assert abs(struct.unpack_from('<f', raw, 0x48)[0] - 1.772928) < 0.00001
OUTPUT.write_bytes(raw)
print(json.dumps({'output': str(OUTPUT), 'size': len(raw),
                  'sha256': hashlib.sha256(raw).hexdigest()}))

second_record = json.loads(SECOND_EVIDENCE.read_text('utf-8'))
assert second_record['status'] == 'observed'
assert second_record['object_rtti'] == record['object_rtti']
assert second_record['world_render_object'] == '0x0'
second_raw = bytes.fromhex(second_record['native_view_fields_hex'])
assert len(second_raw) == 0x60
assert all(abs(actual - saved) < 0.001 for actual, saved in zip(
    struct.unpack_from('<ff', second_raw, 0x08),
    second_record['snapshot_world_center']))
SECOND_OUTPUT.write_bytes(second_raw)
print(json.dumps({'output': str(SECOND_OUTPUT), 'size': len(second_raw),
                  'sha256': hashlib.sha256(second_raw).hexdigest()}))

mini_record = json.loads(MINI_EVIDENCE.read_text('utf-8'))
assert mini_record['status'] == 'observed'
assert mini_record['minimap_object_rtti']['type'] == (
    '.?AVUIGamePlayControlRootMiniMap@uiCommonScript@pa@@')
assert mini_record['minimap_object_rtti']['vtable_rva'] == '0x5674e00'
assert mini_record['minimap_native_matches']['center_xyz'] == ['0x330']
mini_raw = bytes.fromhex(mini_record['minimap_native_center_fields_hex'])
mini_snapshot = bytes.fromhex(mini_record['minimap_snapshot_hex'])
assert len(mini_raw) == 0x80
assert mini_raw[0x30:0x3c] == mini_snapshot[8:20]
assert struct.unpack_from('<ff', mini_raw, 0x28) == (340.0, 340.0)
MINI_OUTPUT.write_bytes(mini_raw)
print(json.dumps({'output': str(MINI_OUTPUT), 'size': len(mini_raw),
                  'sha256': hashlib.sha256(mini_raw).hexdigest()}))

scale_record = json.loads(MINI_SCALE_EVIDENCE.read_text('utf-8'))
assert scale_record['status'] == 'observed'
assert scale_record['object_rtti']['type'] == (
    '.?AVUIGamePlayControlRootMiniMap@uiCommonScript@pa@@')
assert scale_record['object_rtti']['vtable_rva'] == '0x5674e00'
scale_raw = bytes.fromhex(scale_record['native_fields_hex'])
assert len(scale_raw) == 0x280
assert abs(struct.unpack_from('<f', scale_raw, 0x23c)[0] - 3.333375) < 0.00001
assert abs(struct.unpack_from('<f', scale_raw, 0x254)[0] - 3.333375) < 0.00001
MINI_SCALE_OUTPUT.write_bytes(scale_raw)
print(json.dumps({'output': str(MINI_SCALE_OUTPUT), 'size': len(scale_raw),
                  'sha256': hashlib.sha256(scale_raw).hexdigest()}))
