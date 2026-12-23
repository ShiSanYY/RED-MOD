"""Validate and summarize saved read-only 2976 map observations."""

from pathlib import Path
import hashlib
import json
import math
import struct

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
RESEARCH = MOD / 'research/standalone-2976'
WORLD = json.loads((RESEARCH / 'MAP-STATE-VISIBLE.json').read_text('utf-8'))
MINI = json.loads((RESEARCH / 'MAP-STATE-MINIMAP-VISIBLE.json').read_text('utf-8'))
LIVE = json.loads((RESEARCH / 'MAP-STATE-LIVE.json').read_text('utf-8'))
RENDER_NULL = json.loads((RESEARCH / 'MAP-STATE-RENDER-NULL-VISIBLE.json').read_text('utf-8'))
HOOKS = json.loads((ROOT / 'research/update-2976/HOOK-OVERLAP.json').read_text('utf-8'))
GAME_SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
ASI_SHA = '152ba49e195e47542a446e6d79623b5771f073b36a78af85378cd33a6f2d6b79'

for record in (WORLD, MINI, LIVE, RENDER_NULL):
    assert record['status'] == 'observed' and record['read_only']
    assert record['pid'] == 4676 and record['asi_sha256'] == ASI_SHA
assert HOOKS['game_sha256'] == GAME_SHA
world_raw = bytes.fromhex(WORLD['native_view_fields_hex'])
mini_raw = bytes.fromhex(MINI['minimap_native_center_fields_hex'])
assert len(world_raw) == 0x60 and len(mini_raw) == 0x80
world_center = struct.unpack_from('<ff', world_raw, 0x08)
world_canvas = struct.unpack_from('<ff', world_raw, 0x18)
world_units = struct.unpack_from('<f', world_raw, 0x48)[0]
assert all(abs(a - b) < 0.001 for a, b in zip(
    world_center, WORLD['snapshot_world_center']))
assert world_canvas == (1920, 1080) and math.isclose(world_units, 1.772928, abs_tol=1e-5)
mini_size = struct.unpack_from('<ff', mini_raw, 0x28)
mini_center = struct.unpack_from('<fff', mini_raw, 0x30)
assert mini_size == (340, 340)
assert mini_raw[0x30:0x3c] == bytes.fromhex(MINI['minimap_snapshot_hex'])[8:20]
assert MINI['minimap_native_matches']['center_xyz'] == ['0x330']
assert LIVE['world_callback_slot']['xunlu_rva'] == '0x151d50'
assert LIVE['minimap_callback_slot']['xunlu_rva'] == '0x152780'
assert LIVE['world_callback_slot']['game_rva'] is None
assert LIVE['minimap_callback_slot']['game_rva'] is None
assert RENDER_NULL['world_render_object'] == '0x0'
assert abs(RENDER_NULL['snapshot_world_center'][0]) > 1

projection_errors = []
for record in (WORLD, RENDER_NULL):
    raw = bytes.fromhex(record['native_view_fields_hex'])
    center_x, center_z = struct.unpack_from('<ff', raw, 0x08)
    canvas_w, canvas_h = struct.unpack_from('<ff', raw, 0x18)
    pixel_x, pixel_y = struct.unpack_from('<ff', raw, 0x38)
    world_x, world_z = struct.unpack_from('<ff', raw, 0x40)
    units = struct.unpack_from('<f', raw, 0x48)[0]
    predicted = (canvas_w / 2 + (world_x - center_x) / units,
                 canvas_h / 2 - (world_z - center_z) / units)
    error = max(abs(pixel_x - predicted[0]), abs(pixel_y - predicted[1]))
    assert error < 0.001
    projection_errors.append({'sampled_at_utc': record['sampled_at_utc'],
                              'native_canvas_point': [pixel_x, pixel_y],
                              'native_world_point': [world_x, world_z],
                              'predicted_canvas_point': predicted,
                              'max_axis_error_canvas_units': error})
world_callback = 0xda8f60
mini_callback = 0xe13cf0
conflicts = [row for row in HOOKS['resolved_hooks']
             if any(int(row['rva'], 16) <= entry < int(row['rva'], 16) + row['covered_bytes']
                    for entry in (world_callback, mini_callback))]
assert not conflicts

report = {
    'game_exe_sha256': GAME_SHA,
    'read_only_samples': {'world_visible_utc': WORLD['sampled_at_utc'],
                          'minimap_visible_utc': MINI['sampled_at_utc'],
                          'current_slots_utc': LIVE['sampled_at_utc'],
                          'world_render_null_utc': RENDER_NULL['sampled_at_utc']},
    'world': {'rtti': WORLD['object_rtti'], 'center_xz': world_center,
              'canvas': world_canvas, 'world_units_per_canvas_unit': world_units,
              'fixture_sha256': hashlib.sha256(world_raw).hexdigest(),
              'candidate_render_object_0x5a0_present': False,
              'two_native_coordinate_correspondences': projection_errors},
    'minimap': {'rtti': MINI['minimap_object_rtti'],
                'center_xyz': mini_center, 'size': mini_size,
                'fixture_sha256': hashlib.sha256(mini_raw).hexdigest(),
                'projection_scale_verified': False},
    'active_xunlu_0_1_2_slots': {
        'world_wrapper_rva': LIVE['world_callback_slot']['xunlu_rva'],
        'minimap_wrapper_rva': LIVE['minimap_callback_slot']['xunlu_rva'],
        'must_not_load_independent_asi_concurrently': True},
    'other_current_asi_hook_count': len(HOOKS['resolved_hooks']),
    'hook_overlap_with_game_map_callbacks': conflicts,
    'game_visual_validation': False,
}
out = RESEARCH / 'MAP-LIVE-VALIDATION.json'
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'world': report['world']['center_xz'],
                  'minimap': report['minimap']['center_xyz'],
                  'current_xunlu_slot_owners': report['active_xunlu_0_1_2_slots'],
                  'other_hook_overlaps': len(conflicts)}))
